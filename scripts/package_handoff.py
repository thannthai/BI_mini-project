"""Đóng gói file Git và BAK tùy chọn; không lấy cache, .git hoặc file ngoài danh sách."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
import zipfile

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--backup', type=Path)
args = parser.parse_args()
output = args.output.resolve()
if output.exists():
    raise SystemExit(f'File ZIP đã tồn tại, chọn tên mới: {output}')
if subprocess.call(['git', 'diff', '--quiet'], cwd=root) != 0 or \
   subprocess.call(['git', 'diff', '--cached', '--quiet'], cwd=root) != 0:
    raise SystemExit('Commit các thay đổi trước khi đóng gói để manifest khớp commit.')
tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).decode('utf-8').split('\0')
commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
files = [(root / rel, 'BI_mini-project/' + rel) for rel in tracked if rel]
if args.backup:
    backup = args.backup.resolve()
    if not backup.is_file() or backup.suffix.lower() != '.bak':
        raise SystemExit('Backup phải là file .bak hiện có.')
    files.append((backup, 'BI_mini-project/handoff/' + backup.name))
manifest = {'commit': commit, 'files': []}
output.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
    for file, archive_name in files:
        archive.write(file, archive_name)
        manifest['files'].append({'file': archive_name, 'bytes': file.stat().st_size,
                                  'sha256': hashlib.sha256(file.read_bytes()).hexdigest()})
    archive.writestr('BI_mini-project/handoff/manifest.json',
                     json.dumps(manifest, ensure_ascii=False, indent=2))
with zipfile.ZipFile(output) as archive:
    bad = archive.testzip()
    if bad:
        raise SystemExit(f'ZIP không hợp lệ: {bad}')
print(f'Đã tạo {output} ({output.stat().st_size:,} bytes), {len(files)} file + manifest.')
