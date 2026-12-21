// SPDX-License-Identifier: GPL-3.0-or-later
// The isolated UID cannot extract Chaquopy files into the app data directory.
// CPython 3.11 reads uncompressed modules directly from the signed APK via zipimport.
// The service owns one interpreter, on one thread, for the lifetime of one request.
#include <jni.h>
#include <dlfcn.h>
#include <cstddef>
#include <string>

#ifndef SAFEGRAM_PYTHON_LIB
#define SAFEGRAM_PYTHON_LIB "libpython3.11.so"
#endif

namespace {
struct PyObject;
using Size = std::ptrdiff_t;

// CPython stable ABI. Resolve from this app's packaged libpython, never a plugin path.
// https://docs.python.org/3.11/c-api/init.html
template<class T>
T symbol(void *lib, const char *name) {
    return reinterpret_cast<T>(dlsym(lib, name));
}

jbyteArray run(JNIEnv *env, const std::string &path, const std::string &source, bool extera) {
    void *lib = dlopen(SAFEGRAM_PYTHON_LIB, RTLD_NOW | RTLD_LOCAL);
    if (!lib) return nullptr;
    auto initialized = symbol<int (*)()>(lib, "Py_IsInitialized");
    auto setPath = symbol<void (*)(const wchar_t *)>(lib, "Py_SetPath");
    auto decode = symbol<wchar_t *(*)(const char *, size_t *)>(lib, "Py_DecodeLocale");
    auto freeRaw = symbol<void (*)(void *)>(lib, "PyMem_RawFree");
    auto init = symbol<void (*)(int)>(lib, "Py_InitializeEx");
    auto importModule = symbol<PyObject *(*)(const char *)>(lib, "PyImport_ImportModule");
    auto call = symbol<PyObject *(*)(PyObject *, const char *, const char *, ...)>(lib, "PyObject_CallMethod");
    auto utf8 = symbol<const char *(*)(PyObject *, Size *)>(lib, "PyUnicode_AsUTF8AndSize");
    auto noSite = symbol<int *>(lib, "Py_NoSiteFlag");
    auto ignoreEnv = symbol<int *>(lib, "Py_IgnoreEnvironmentFlag");
    if (!initialized || !setPath || !decode || !freeRaw || !init || !importModule ||
        !call || !utf8 || !noSite || !ignoreEnv || initialized()) return nullptr;

    *noSite = *ignoreEnv = 1;
    wchar_t *wide = decode(path.c_str(), nullptr);
    if (!wide) return nullptr;
    setPath(wide);
    freeRaw(wide);
    init(0);
    PyObject *entry = importModule("safegram_entry");
    if (!entry) return nullptr;
    PyObject *result = call(entry, extera ? "run_extera" : "run", "s", source.c_str());
    if (!result) return nullptr;
    Size length = 0;
    const char *bytes = utf8(result, &length);
    if (!bytes || length < 0 || length > 8192) return nullptr;
    jbyteArray output = env->NewByteArray(static_cast<jsize>(length));
    if (output && length) {
        env->SetByteArrayRegion(output, 0, static_cast<jsize>(length), reinterpret_cast<const jbyte *>(bytes));
    }
    // No Py_Finalize: the worker exits after the reply, without running plugin atexit handlers.
    return output;
}
}  // namespace

extern "C" JNIEXPORT jbyteArray JNICALL
Java_io_safegram_plugins_IsolatedPython_execute(JNIEnv *env, jclass, jstring apk, jbyteArray data, jboolean extera) {
    if (!apk || !data) return nullptr;
    const jsize n = env->GetArrayLength(data);
    if (n <= 0 || n > 128 * 1024) return nullptr;
    std::string source(n, '\0');
    env->GetByteArrayRegion(data, 0, n, reinterpret_cast<jbyte *>(source.data()));
    if (env->ExceptionCheck() || source.find('\0') != std::string::npos) return nullptr;
    const char *name = env->GetStringUTFChars(apk, nullptr);
    if (!name) return nullptr;
    std::string path(name);
    env->ReleaseStringUTFChars(apk, name);
    return run(env, path + "/assets/safegram_python", source, extera == JNI_TRUE);
}
