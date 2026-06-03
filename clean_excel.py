import os
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

SRC = 'C:/Users/26611/Desktop/claude all/C-clean/temp_work.xlsx'
DST = 'C:/Users/26611/Desktop/类乳产品调研表_整理版.xlsx'

# Patch openpyxl to handle unknown image extensions gracefully
from openpyxl.packaging.manifest import Manifest
_orig = Manifest._register_mimetypes
def _fixed(self, filenames):
    import mimetypes
    for fn in filenames:
        ext = os.path.splitext(fn)[-1]
        if not ext: continue
        try:
            mime = mimetypes.types_map[True][ext]
        except (KeyError, TypeError):
            # Try flat dict
            try:
                mime = mimetypes.types_map[ext]
            except KeyError:
                mime = 'application/octet-stream'
        from openpyxl.packaging.manifest import FileExtension
        self.Default.append(FileExtension(ext[1:], mime))
Manifest._register_mimetypes = _fixed

print('Loading file...')
wb = openpyxl.load_workbook(SRC)
ws = wb[wb.sheetnames[0]]

thin = Side(style='thin', color='D0D0D0')
border = Border(left=thin, right=thin, top=thin, bottom=thin)
header_font = Font(name='微软雅黑', size=11, bold=True)
data_font = Font(name='微软雅黑', size=10)
header_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
data_align = Alignment(horizontal='left', vertical='center', wrap_text=True)

# Format headers (rows 1-2)
for row in ws.iter_rows(min_row=1, max_row=2, min_col=1, max_col=ws.max_column):
    for cell in row:
        if cell.value is not None:
            cell.font = header_font
            cell.alignment = header_align

# Format data (rows 3+)
for row in ws.iter_rows(min_row=3, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
    for cell in row:
        if cell.value is not None:
            cell.font = data_font
            cell.alignment = data_align

# Borders
for row in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
    for cell in row:
        if cell.value is not None:
            cell.border = border

# Column widths (auto-fit, cap 50)
for col_idx in range(1, ws.max_column + 1):
    letter = get_column_letter(col_idx)
    max_w = 8
    for row_idx in range(1, min(ws.max_row + 1, 160)):
        cell = ws.cell(row=row_idx, column=col_idx)
        if cell.value:
            s = str(cell.value)
            w = sum(2 if ord(c) > 127 else 1 for c in s[:100])
            max_w = max(max_w, min(w + 2, 50))
    ws.column_dimensions[letter].width = max_w

# Row heights
ws.row_dimensions[1].height = 28
ws.row_dimensions[2].height = 24
for r in range(3, ws.max_row + 1):
    ws.row_dimensions[r].height = max(20, ws.row_dimensions[r].height or 20)

# Freeze headers
ws.freeze_panes = 'A3'

# Resize images
for img in ws._images:
    try:
        img.width = min(img.width, 120)
        img.height = min(img.height, 90)
    except:
        pass

wb.save(DST)
size_mb = os.path.getsize(DST) / 1024 / 1024
print(f'Done! Saved to desktop: 类乳产品调研表_整理版.xlsx')
print(f'Size: {size_mb:.1f} MB, Rows: {ws.max_row}, Cols: {ws.max_column}, Images: {len(ws._images)}')
