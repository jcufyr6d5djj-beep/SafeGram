# SPDX-License-Identifier: GPL-3.0-or-later
"""One explicitly selected UTF-8 script per worker. Android supplies the isolation."""

import sys


class _Output:
    def __init__(self):
        self.text = ""

    def write(self, value):
        self.text += value[:2048 - len(self.text)]
        return len(value)

    def flush(self):
        pass


def run(source, client=None):
    output = _Output()
    saved = sys.stdout, sys.stderr
    try:
        sys.stdout = sys.stderr = output
        scope = {"__name__": "__main__", "client": client}
        exec(compile(source.removeprefix("\ufeff"), "<SafeGram>", "exec"), scope)
        return output.text
    finally:
        sys.stdout, sys.stderr = saved


# The compatibility format is interpreted rather than executed. No Python code
# objects, Java objects, callbacks, or file/network handles are passed to it.
class _Unsupported(Exception):
    pass


def run_extera(source):
    import ast

    if not isinstance(source, str) or len(source.encode("utf-8")) > 128 * 1024:
        return "Файл слишком большой."
    source = source.removeprefix("\ufeff")
    output = _Output()
    names = {}
    settings = {}
    constructors = {"Header", "Switch", "Selector", "Divider", "Text"}
    metadata = {"__id__", "__name__", "__description__", "__author__", "__version__",
                "__icon__", "__min_version__", "__min_extera_version__"}
    budget = 2000

    def tick():
        nonlocal budget
        budget -= 1
        if budget < 0:
            raise _Unsupported("превышен лимит операций")

    def literal(node, local, depth=0):
        tick()
        if depth > 16:
            raise _Unsupported("слишком глубокая структура")
        get = lambda x: literal(x, local, depth + 1)
        if isinstance(node, ast.Constant) and type(node.value) in (str, int, bool, type(None)):
            value = node.value
            if type(value) is str and len(value) > 512:
                raise _Unsupported("слишком длинный текст")
            if type(value) is int and abs(value) > 1000000:
                raise _Unsupported("слишком большое число")
            return value
        if isinstance(node, (ast.List, ast.Tuple)) and len(node.elts) <= 32:
            return [get(x) for x in node.elts]
        if isinstance(node, ast.Name) and node.id in local:
            return local[node.id]
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in constructors:
                kind = node.func.id
                if len(node.args) > 1 or len(node.keywords) > 8:
                    raise _Unsupported("лишние параметры настройки")
                fields = {}
                if node.args:
                    fields["text"] = get(node.args[0])
                allowed = {"key", "text", "title", "subtext", "default", "items", "options"}
                for arg in node.keywords:
                    if arg.arg not in allowed or arg.arg in fields:
                        raise _Unsupported("неподдерживаемый параметр настройки")
                    fields[arg.arg] = get(arg.value)
                text = fields.get("text", fields.get("title", ""))
                if type(text) is not str:
                    raise _Unsupported("неверный заголовок")
                if kind in ("Switch", "Selector"):
                    key = fields.get("key")
                    if type(key) is not str or not key.isidentifier() or len(key) > 64:
                        raise _Unsupported("неверный ключ настройки")
                    value = fields.get("default", False if kind == "Switch" else 0)
                    if kind == "Switch" and type(value) is not bool:
                        raise _Unsupported("неверное значение Switch")
                    if kind == "Selector":
                        opts = fields.get("items", fields.get("options"))
                        if (type(opts) is not list or not opts or any(type(x) is not str for x in opts)
                                or type(value) is not int or not 0 <= value < len(opts)):
                            raise _Unsupported("неверные варианты Selector")
                        actual = settings.get(key, value)
                        if type(actual) is not int or not 0 <= actual < len(opts):
                            raise _Unsupported("неверное сохранённое значение Selector")
                        value = opts[actual]
                    else:
                        actual = settings.get(key, value)
                        if type(actual) is not bool:
                            raise _Unsupported("неверное сохранённое значение Switch")
                        value = "вкл" if actual else "выкл"
                    text += " · " + str(value)
                return ("setting", kind, text)
            if (isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "self" and node.func.attr == "get_setting"
                    and not node.keywords and 1 <= len(node.args) <= 2):
                key = get(node.args[0])
                if type(key) is not str or not key.isidentifier():
                    raise _Unsupported("неверный ключ")
                return settings.get(key, get(node.args[1]) if len(node.args) == 2 else None)
        raise _Unsupported("неподдерживаемое выражение")

    def body(method):
        local = {}
        if method is None:
            return None
        for stmt in method.body:
            tick()
            if isinstance(stmt, ast.Pass):
                continue
            if isinstance(stmt, ast.Return):
                if stmt is not method.body[-1]:
                    raise _Unsupported("неподдерживаемый ранний return")
                return literal(stmt.value, local) if stmt.value else None
            if (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
                    and isinstance(stmt.targets[0], ast.Name) and stmt.targets[0].id != "self"):
                local[stmt.targets[0].id] = literal(stmt.value, local)
                continue
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and type(stmt.value.value) is str:
                continue
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                call = stmt.value
                if call.keywords:
                    raise _Unsupported("неподдерживаемые параметры вызова")
                if isinstance(call.func, ast.Name) and call.func.id == "print":
                    values = [literal(x, local) for x in call.args]
                    if any(type(x) not in (str, int, bool, type(None)) for x in values):
                        raise _Unsupported("неподдерживаемый вывод")
                    output.write(" ".join(map(str, values)) + "\n")
                    continue
                if (isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name)
                        and call.func.value.id == "self"):
                    args = [literal(x, local) for x in call.args]
                    if call.func.attr == "log" and len(args) == 1 and type(args[0]) is str:
                        output.write(args[0] + "\n")
                        continue
                    if (call.func.attr == "set_setting" and len(args) == 2 and type(args[0]) is str
                            and args[0].isidentifier() and len(args[0]) <= 64 and len(settings) < 32
                            and type(args[1]) in (str, bool, int, type(None))):
                        settings[args[0]] = args[1]
                        continue
            raise _Unsupported("неподдерживаемая операция BasePlugin")
        return None

    try:
        tree = ast.parse(source, filename="<SafeGram compatibility>", mode="exec")
        if sum(1 for _ in ast.walk(tree)) > 2000:
            raise _Unsupported("слишком много инструкций")
        klass = None
        base_imported = False
        for node in tree.body:
            tick()
            if isinstance(node, ast.ImportFrom) and not node.level:
                # Type hints are syntax only in this preview. Do not import or evaluate them.
                allowed = (
                    {"BasePlugin"} if node.module == "base_plugin"
                    else constructors if node.module == "ui.settings"
                    else {"Any", "List"} if node.module == "typing"
                    else set()
                )
                if not allowed or any(alias.asname or alias.name not in allowed for alias in node.names):
                    raise _Unsupported("запрещённый импорт")
                if node.module == "base_plugin":
                    base_imported = True
            elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in metadata:
                value = literal(node.value, {})
                if type(value) is not str:
                    raise _Unsupported("метаданные должны быть текстом")
                names[node.targets[0].id] = value
            elif isinstance(node, ast.ClassDef) and klass is None and not node.decorator_list and not node.keywords and len(node.bases) == 1 and isinstance(node.bases[0], ast.Name) and node.bases[0].id == "BasePlugin":
                klass = node
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and type(node.value.value) is str:
                continue
            else:
                raise _Unsupported("запрещённый код вне класса")
        if not base_imported or klass is None:
            raise _Unsupported("нужен один класс BasePlugin")
        methods = {}
        for node in klass.body:
            if isinstance(node, ast.Pass) or (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and type(node.value.value) is str):
                continue
            if not isinstance(node, ast.FunctionDef) or node.name not in {"on_plugin_load", "on_plugin_unload", "create_settings"} or node.name in methods:
                raise _Unsupported("неподдерживаемый метод")
            args = node.args
            annotation = node.returns
            static_list_hint = (node.name == "create_settings" and isinstance(annotation, ast.Subscript)
                    and isinstance(annotation.value, ast.Name) and annotation.value.id in {"List", "list"}
                    and isinstance(annotation.slice, ast.Name) and annotation.slice.id == "Any")
            if (node.decorator_list or (annotation is not None and not static_list_hint)
                    or args.posonlyargs or args.vararg or args.kwarg or args.kwonlyargs
                    or args.defaults or len(args.args) != 1 or args.args[0].arg != "self" or args.args[0].annotation):
                raise _Unsupported("неподдерживаемая сигнатура")
            methods[node.name] = node
        output.write("exteraGram · " + names.get("__name__", klass.name)[:128] + "\n")
        body(methods.get("on_plugin_load"))
        rows = body(methods.get("create_settings"))
        if rows is not None:
            if type(rows) is not list or any(type(row) is not tuple or len(row) != 3 or row[0] != "setting" for row in rows):
                raise _Unsupported("create_settings должен вернуть список настроек")
            output.write("Предпросмотр настроек (без изменений клиента):\n")
            for _, kind, text in rows:
                output.write(kind + ": " + text + "\n")
        body(methods.get("on_plugin_unload"))
        return output.text
    except _Unsupported as exc:
        return "Плагин не применён: " + str(exc) + "."
    except SyntaxError as exc:
        if isinstance(exc.lineno, int) and 0 < exc.lineno <= 131072:
            return f"Плагин не применён: ошибка синтаксиса, строка {exc.lineno}."
        return "Плагин не применён: ошибка синтаксиса."
    except (ValueError, TypeError, RecursionError, MemoryError):
        return "Плагин не применён: неверный или слишком сложный синтаксис."
