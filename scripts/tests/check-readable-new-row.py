#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Source/resource compatibility checks for the settings row only; never starts Android."""
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

def main():
    root=Path(sys.argv[1])/'TMessagesProj/src/main'
    source=(root/'java/org/telegram/ui/SettingsActivity.java').read_text()
    row=source.split('class SettingCell extends',1)[1].split('class SuggestionCell extends',1)[0]
    producer=(root/'java/org/telegram/ui/Cells/TextCell.java').read_text()
    assert 'spannableStringBuilder.append("  d");' in producer
    assert 'span = new FilterCreateActivity.NewSpan(' in producer
    assert 'titleView.setText(readableSettingsTitle(title));' in row
    assert 'rowLabel(titleView.getText(), subtitleView.getText(), value)' in row
    assert 'styled.charAt(end - 1)' in row and 'styled.getSpanStart(chips[0]) != end - 1' in row
    assert 'result.removeSpan(chips[0])' in row and 'result.replace(end - 1, end, label)' in row
    for d, expected in [('values','New'),('values-ru','Новое')]:
        res=ET.parse(root/'res'/d/'safegram_settings_home.xml')
        assert [e.text for e in res.findall("./string[@name='sg_settings_row_new']")]==[expected]
    print('Source/locale contract passed (no emulator or accessibility service).')
if __name__=='__main__':
    main()
