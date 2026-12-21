#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
kit="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
dest="${1:-SafeGram-src}"
[[ ! -e "$dest" && ! -L "$dest" ]] || { echo 'Choose a new directory for the checkout.' >&2; exit 2; }
IFS= read -r commit < "$kit/upstream.lock"
[[ "$commit" =~ ^[a-f0-9]{40}$ ]] || exit 2
git init -- "$dest"
git -C "$dest" remote add origin https://github.com/exteraSquad/exteraGram.git
git -C "$dest" fetch --depth=1 origin "$commit"
git -C "$dest" checkout --detach FETCH_HEAD
[[ "$(git -C "$dest" rev-parse HEAD)" == "$commit" ]] || exit 2
git -C "$dest" apply --check "$kit/patches/safegram-full.patch"
git -C "$dest" apply "$kit/patches/safegram-full.patch"
git -C "$dest" apply --check "$kit/patches/safegram-login-and-cache.patch"
git -C "$dest" apply "$kit/patches/safegram-login-and-cache.patch"
git -C "$dest" apply --check "$kit/patches/safegram-brand.patch"
git -C "$dest" apply "$kit/patches/safegram-brand.patch"
git -C "$dest" apply --check "$kit/patches/safegram-ui-plugin-import.patch"
git -C "$dest" apply "$kit/patches/safegram-ui-plugin-import.patch"
git -C "$dest" apply --check "$kit/patches/safegram-settings-cleanup.patch"
git -C "$dest" apply "$kit/patches/safegram-settings-cleanup.patch"
git -C "$dest" apply --check "$kit/patches/safegram-preview-package.patch"
git -C "$dest" apply "$kit/patches/safegram-preview-package.patch"
git -C "$dest" apply --check "$kit/patches/safegram-ios-shell.patch"
git -C "$dest" apply "$kit/patches/safegram-ios-shell.patch"
git -C "$dest" apply --check "$kit/patches/safegram-ios-composer.patch"
git -C "$dest" apply "$kit/patches/safegram-ios-composer.patch"
git -C "$dest" apply --check "$kit/patches/safegram-ios-settings.patch"
git -C "$dest" apply "$kit/patches/safegram-ios-settings.patch"
git -C "$dest" apply --check "$kit/patches/safegram-dex-lab-gate.patch"
git -C "$dest" apply "$kit/patches/safegram-dex-lab-gate.patch"
git -C "$dest" apply --check "$kit/patches/safegram-static-plugin-review.patch"
git -C "$dest" apply "$kit/patches/safegram-static-plugin-review.patch"
git -C "$dest" apply --check "$kit/patches/safegram-visual-v3.patch"
git -C "$dest" apply "$kit/patches/safegram-visual-v3.patch"
git -C "$dest" apply --check "$kit/patches/safegram-hooks.patch"
git -C "$dest" apply "$kit/patches/safegram-hooks.patch"
git -C "$dest" apply --check "$kit/patches/safegram-draft-preview.patch"
git -C "$dest" apply "$kit/patches/safegram-draft-preview.patch"
git -C "$dest" apply --check "$kit/patches/safegram-plugin-warning.patch"
git -C "$dest" apply "$kit/patches/safegram-plugin-warning.patch"
git -C "$dest" apply --check "$kit/patches/safegram-hooks-default-off.patch"
git -C "$dest" apply "$kit/patches/safegram-hooks-default-off.patch"
git -C "$dest" apply --check "$kit/patches/safegram-ru-and-plugin-download.patch"
git -C "$dest" apply "$kit/patches/safegram-ru-and-plugin-download.patch"
git -C "$dest" apply --check "$kit/patches/safegram-glass-preset.patch"
git -C "$dest" apply "$kit/patches/safegram-glass-preset.patch"
git -C "$dest" apply --check "$kit/patches/safegram-visible-brand-storage.patch"
git -C "$dest" apply "$kit/patches/safegram-visible-brand-storage.patch"
git -C "$dest" apply --check "$kit/patches/safegram-brand-translations.patch"
git -C "$dest" apply "$kit/patches/safegram-brand-translations.patch"
git -C "$dest" apply --check "$kit/patches/safegram-more-hooks.patch"
git -C "$dest" apply "$kit/patches/safegram-more-hooks.patch"
git -C "$dest" apply --check "$kit/patches/safegram-hook-catalog.patch"
git -C "$dest" apply "$kit/patches/safegram-hook-catalog.patch"
git -C "$dest" apply --check "$kit/patches/safegram-capability-packs.patch"
git -C "$dest" apply "$kit/patches/safegram-capability-packs.patch"
git -C "$dest" apply --check "$kit/patches/safegram-draft-undo-and-talkback.patch"
git -C "$dest" apply "$kit/patches/safegram-draft-undo-and-talkback.patch"
git -C "$dest" apply --check "$kit/patches/safegram-reduce-transparency.patch"
git -C "$dest" apply "$kit/patches/safegram-reduce-transparency.patch"
git -C "$dest" apply --check "$kit/patches/safegram-music-sleep-timer.patch"
git -C "$dest" apply "$kit/patches/safegram-music-sleep-timer.patch"
git -C "$dest" apply --check "$kit/patches/safegram-runtime-consent.patch"
git -C "$dest" apply "$kit/patches/safegram-runtime-consent.patch"
git -C "$dest" apply --check "$kit/patches/safegram-plugin-runtime.patch"
git -C "$dest" apply "$kit/patches/safegram-plugin-runtime.patch"
git -C "$dest" apply --check "$kit/patches/safegram-compat-and-owner.patch"
git -C "$dest" apply "$kit/patches/safegram-compat-and-owner.patch"
git -C "$dest" apply --check "$kit/patches/safegram-plugin-polish.patch"
git -C "$dest" apply "$kit/patches/safegram-plugin-polish.patch"
git -C "$dest" apply --check "$kit/patches/safegram-plugin-center-next.patch"
git -C "$dest" apply "$kit/patches/safegram-plugin-center-next.patch"
git -C "$dest" apply --check "$kit/patches/safegram-recipe-appearance-lab.patch"
git -C "$dest" apply "$kit/patches/safegram-recipe-appearance-lab.patch"
git -C "$dest" apply --check "$kit/patches/safegram-recipe-shelf-shortcuts.patch"
git -C "$dest" apply "$kit/patches/safegram-recipe-shelf-shortcuts.patch"
git -C "$dest" apply --check "$kit/patches/safegram-text-backup-workbench.patch"
git -C "$dest" apply "$kit/patches/safegram-text-backup-workbench.patch"
git -C "$dest" apply --check "$kit/patches/safegram-workshop-presets-palette.patch"
git -C "$dest" apply "$kit/patches/safegram-workshop-presets-palette.patch"
git -C "$dest" apply --check "$kit/patches/safegram-builder-rights-comfort.patch"
git -C "$dest" apply "$kit/patches/safegram-builder-rights-comfort.patch"

git -C "$dest" apply --check "$kit/patches/safegram-outline-permissions-snapshots.patch"
git -C "$dest" apply "$kit/patches/safegram-outline-permissions-snapshots.patch"

git -C "$dest" apply --check "$kit/patches/safegram-hooks-provenance-visual-layers.patch" "$kit/patches/safegram-mega-upload.patch"
git -C "$dest" apply "$kit/patches/safegram-hooks-provenance-visual-layers.patch" "$kit/patches/safegram-mega-upload.patch"

git -C "$dest" apply --check "$kit/patches/safegram-batch-privacy-appearance.patch"
git -C "$dest" apply "$kit/patches/safegram-batch-privacy-appearance.patch"

# Install the workers and the bundled checks before mirroring the Full settings UI.
# Never copy tests, examples, third-party programs, or local Gradle outputs into the APK.
install_source() {
    local path="$dest/TMessagesProj/$2"
    [[ ! -e "$path" && ! -L "$path" ]] || { echo "Duplicate runtime source $path" >&2; exit 2; }
    install -Dm644 "$kit/$1" "$path"
}
for unit in IsolatedPython PluginLauncher PluginProgram PluginWorker; do
    path="java/io/safegram/plugins/$unit.java"
    install_source "runtime/$path" "src/main/$path"
done
for unit in IPluginWorker IPluginOutput; do
    path="aidl/io/safegram/plugins/$unit.aidl"
    install_source "runtime/$path" "src/main/$path"
done
for unit in CheckService Diagnostics ProfileCheck Protocol; do
    path="java/io/safegram/runner/$unit.java"
    install_source "runner/src/main/$path" "src/main/$path"
done
install_source runtime/jni/safegram_python.cpp jni/safegram_python.cpp
install_source runtime/python/safegram_entry.py src/main/python/safegram_entry.py
install_source runner/src/main/python/profile_check.py src/main/python/profile_check.py
grep -Fq 'public static final boolean SUPPORTS_FPNV = false;' "$dest/TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java"
rm -f -- "$dest/TMessagesProj/google-services.json"
# Remove the old SafeGram same-UID worker after installing runtime sources.
git -C "$dest" apply --check "$kit/patches/safegram-remove-client-plugin-uid.patch"
git -C "$dest" apply "$kit/patches/safegram-remove-client-plugin-uid.patch"
git -C "$dest" apply --check "$kit/patches/safegram-plugin-review-lifecycle.patch"
git -C "$dest" apply "$kit/patches/safegram-plugin-review-lifecycle.patch"
git -C "$dest" apply --check "$kit/patches/safegram-selective-backup-recipe-audit.patch"
git -C "$dest" apply "$kit/patches/safegram-selective-backup-recipe-audit.patch"

git -C "$dest" apply --check "$kit/patches/safegram-hook-generation.patch"
git -C "$dest" apply "$kit/patches/safegram-hook-generation.patch"

git -C "$dest" apply --check "$kit/patches/safegram-grouped-plugin-workshop.patch"
git -C "$dest" apply "$kit/patches/safegram-grouped-plugin-workshop.patch"
git -C "$dest" apply --check "$kit/patches/safegram-disable-upstream-updater-entrypoints.patch"
git -C "$dest" apply "$kit/patches/safegram-disable-upstream-updater-entrypoints.patch"

git -C "$dest" apply --check "$kit/patches/safegram-settings-layout-model.patch"
git -C "$dest" apply "$kit/patches/safegram-settings-layout-model.patch"
git -C "$dest" apply --check "$kit/patches/safegram-settings-layout-ui.patch"
git -C "$dest" apply "$kit/patches/safegram-settings-layout-ui.patch"
git -C "$dest" apply --check "$kit/patches/safegram-settings-layout-polish.patch"
git -C "$dest" apply "$kit/patches/safegram-settings-layout-polish.patch"
git -C "$dest" apply --check "$kit/patches/safegram-settings-layout-host.patch"
git -C "$dest" apply "$kit/patches/safegram-settings-layout-host.patch"
git -C "$dest" apply --check "$kit/patches/safegram-draft-confirmation-generation.patch"
git -C "$dest" apply "$kit/patches/safegram-draft-confirmation-generation.patch"

git -C "$dest" apply --check "$kit/patches/safegram-review-surfaces-and-settings-link.patch"
git -C "$dest" apply "$kit/patches/safegram-review-surfaces-and-settings-link.patch"

git -C "$dest" apply --check "$kit/patches/grouped-workshop-navigation-guard.patch"
git -C "$dest" apply "$kit/patches/grouped-workshop-navigation-guard.patch"
git -C "$dest" apply --check "$kit/patches/safegram-visual-layers-polish.patch"
git -C "$dest" apply "$kit/patches/safegram-visual-layers-polish.patch"
git -C "$dest" apply --check "$kit/patches/safegram-appearance-ux-qa.patch"
git -C "$dest" apply "$kit/patches/safegram-appearance-ux-qa.patch"

git -C "$dest" apply --check "$kit/patches/safegram-grant-storage-report.patch"
git -C "$dest" apply "$kit/patches/safegram-grant-storage-report.patch"

git -C "$dest" apply --check "$kit/patches/safegram-chat-glass-polish.patch"
git -C "$dest" apply "$kit/patches/safegram-chat-glass-polish.patch"
git -C "$dest" apply --check "$kit/patches/safegram-permission-review-style.patch"
git -C "$dest" apply "$kit/patches/safegram-permission-review-style.patch"
git -C "$dest" apply --check "$kit/patches/safegram-matrix-report-adapter.patch"
git -C "$dest" apply "$kit/patches/safegram-matrix-report-adapter.patch"
git -C "$dest" apply --check "$kit/patches/recipe-compare-lifecycle.patch"
git -C "$dest" apply "$kit/patches/recipe-compare-lifecycle.patch"
git -C "$dest" apply --check "$kit/patches/safegram-appearance-layout-presets.patch"
git -C "$dest" apply "$kit/patches/safegram-appearance-layout-presets.patch"
git -C "$dest" apply --check "$kit/patches/safegram-bottom-tabs-qa.patch"
git -C "$dest" apply "$kit/patches/safegram-bottom-tabs-qa.patch"
git -C "$dest" apply --check "$kit/patches/safegram-retire-legacy-update-cache.patch"
git -C "$dest" apply "$kit/patches/safegram-retire-legacy-update-cache.patch"
git -C "$dest" apply --check "$kit/patches/safegram-document-display-name.patch"
git -C "$dest" apply "$kit/patches/safegram-document-display-name.patch"
git -C "$dest" apply --check "$kit/patches/safegram-import-review-ux.patch"
git -C "$dest" apply "$kit/patches/safegram-import-review-ux.patch"
git -C "$dest" apply --check "$kit/patches/safegram-gallery-access-polish.patch"
git -C "$dest" apply "$kit/patches/safegram-gallery-access-polish.patch"
git -C "$dest" apply --check "$kit/patches/safegram-chat-row-qa.patch"
git -C "$dest" apply "$kit/patches/safegram-chat-row-qa.patch"
git -C "$dest" apply --check "$kit/patches/safegram-chat-search-empty.patch"
git -C "$dest" apply "$kit/patches/safegram-chat-search-empty.patch"
git -C "$dest" apply --check "$kit/patches/safegram-profile-import-clarity.patch"
git -C "$dest" apply "$kit/patches/safegram-profile-import-clarity.patch"
git -C "$dest" apply --check "$kit/patches/workshop-plan-chooser.patch"
git -C "$dest" apply "$kit/patches/workshop-plan-chooser.patch"
git -C "$dest" apply --check "$kit/patches/safegram-app-icon-qa.patch"
git -C "$dest" apply "$kit/patches/safegram-app-icon-qa.patch"
git -C "$dest" apply --check "$kit/patches/safegram-plugin-repeat-status.patch"
git -C "$dest" apply "$kit/patches/safegram-plugin-repeat-status.patch"
git -C "$dest" apply --check "$kit/patches/recipe-editor-confirmation.patch"
git -C "$dest" apply "$kit/patches/recipe-editor-confirmation.patch"
git -C "$dest" apply --check "$kit/patches/safegram-onboarding-qa.patch"
git -C "$dest" apply "$kit/patches/safegram-onboarding-qa.patch"
git -C "$dest" apply --check "$kit/patches/safegram-support-preview-polish.patch"
git -C "$dest" apply "$kit/patches/safegram-support-preview-polish.patch"
git -C "$dest" apply --check "$kit/patches/safegram-profile-picker-lifecycle.patch"
git -C "$dest" apply "$kit/patches/safegram-profile-picker-lifecycle.patch"

# Built-in Kotlin can discover the existing full Java tree even after AGP is
# pointed elsewhere. Remove the old plugin implementation from the reconstructed
# checkout before installing only the shim plus SafeGram's guarded UI there.
legacy_plugins="$dest/TMessagesProj/src/full/java/com/exteragram/messenger/plugins"
safe_plugins="$dest/TMessagesProj/src/lite/java/com/exteragram/messenger/plugins"
[[ -d "$legacy_plugins" && ! -L "$legacy_plugins" && -d "$safe_plugins" && ! -L "$safe_plugins" ]]
rm -rf -- "$legacy_plugins"
cp -a -- "$safe_plugins" "$legacy_plugins"
test ! -e "$legacy_plugins/xposed"
grep -q 'reviewVisualFile' "$legacy_plugins/ui/PluginsActivity.kt"

if [[ "${SAFEGRAM_SKIP_SUBMODULES:-0}" != 1 ]]; then
    git -C "$dest" -c protocol.file.allow=never submodule update --init --recursive --depth 1 --jobs 4
fi
