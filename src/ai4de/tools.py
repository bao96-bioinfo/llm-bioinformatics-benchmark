"""The same bounded file tools and restricted analysis execution for all CLIs."""

from pathlib import Path
import re
import subprocess
import uuid

from .artifacts import safe_path, sha256_file


class TaskTools:
    def __init__(self, input_dir, work_dir, runtime):
        self.input_dir, self.work_dir = Path(input_dir).resolve(), Path(work_dir).resolve()
        self.runtime = runtime

    def _path(self, path, write=False):
        parts = Path(path).parts
        if len(parts) < 2 or parts[0] not in ('input', 'work') or (write and parts[0] != 'work'):
            raise ValueError('Paths must name files under input/ or work/; only work/ is writable')
        return safe_path(self.input_dir if parts[0] == 'input' else self.work_dir, str(Path(*parts[1:])))

    def dispatch(self, action):
        name = action['action']
        if name == 'list_files':
            files = []
            for prefix, root in (('input', self.input_dir), ('work', self.work_dir)):
                for p in sorted(root.rglob('*')):
                    if p.is_file() and not p.is_symlink():
                        safe_path(root, p.relative_to(root))
                        files.append({'path': prefix + '/' + p.relative_to(root).as_posix(), 'bytes': p.stat().st_size})
            return {'files': files}
        if name == 'read_file':
            path = self._path(action['path'])
            offset, limit = action.get('offset', 0), action.get('limit', 200)
            if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 1000:
                raise ValueError('Invalid offset/limit')
            contains = action.get('contains')
            if contains is not None and not isinstance(contains, str):
                raise ValueError('contains must be a string or null')
            lines, count, used, exhausted = [], 0, 0, True
            with path.open() as stream:
                for number, line in enumerate(stream):
                    if contains and number and contains not in line:
                        continue
                    count += 1
                    if count <= offset:
                        continue
                    if len(lines) >= limit or used + len(line.encode()) > 200_000:
                        if not lines:
                            raise ValueError('A single line exceeds the read limit')
                        exhausted = False
                        break
                    lines.append(line.rstrip('\n')); used += len(line.encode())
            return {'path': action['path'], 'text': '\n'.join(lines),
                    'next_offset': None if exhausted else offset + len(lines), 'sha256': sha256_file(path)}
        if name == 'write_file':
            path = self._path(action['path'], write=True)
            content = action['content']
            if not isinstance(content, str) or len(content.encode()) > 2_000_000:
                raise ValueError('File content must be text within the 2 MB write limit')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
            return {'path': action['path'], 'sha256': sha256_file(path)}
        if name == 'run_code':
            return self._run(action)
        raise ValueError('Unknown shared tool action')

    def _run(self, action):
        image = self.runtime.get('container_image', '')
        if not re.fullmatch(r'[A-Za-z0-9./_:-]+@sha256:[0-9a-f]{64}', image):
            raise ValueError('A verified container image with a sha256 digest is required; host execution is unavailable')
        path = self._path(action['path'], write=True)
        engine = {'.R': 'Rscript', '.py': 'python3'}.get(path.suffix)
        if engine is None or not path.is_file():
            raise ValueError('run_code requires a saved .R or .py file')
        args = action.get('args', [])
        if not isinstance(args, list) or any(not isinstance(x, str) for x in args):
            raise ValueError('Code arguments must be a list of strings')
        name = 'ai4de-' + uuid.uuid4().hex
        command = ['docker', 'run', '--rm', '--pull', 'never', '--name', name, '--network', 'none',
                   '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges',
                   '--pids-limit', '256', '--memory', '8g', '--cpus', '2', '--tmpfs', '/tmp:rw,nosuid,size=1g',
                   '--mount', f'type=bind,source={self.input_dir},target=/input,readonly',
                   '--mount', f'type=bind,source={self.work_dir},target=/work', '--workdir', '/work',
                   image, engine, '/work/' + path.relative_to(self.work_dir).as_posix(), *args]
        code_hash = sha256_file(path)
        try:
            process = subprocess.run(command, capture_output=True, text=True, timeout=self.runtime.get('code_timeout_seconds', 600))
            return {'returncode': process.returncode, 'stdout': process.stdout, 'stderr': process.stderr,
                    'code_path': action['path'], 'code_sha256': code_hash, 'container_image': image}
        except subprocess.TimeoutExpired as exc:
            return {'returncode': None, 'error': 'code_timeout', 'code_path': action['path'],
                    'code_sha256': code_hash, 'container_image': image,
                    'stdout': (exc.stdout or b'').decode(errors='replace') if isinstance(exc.stdout, bytes) else exc.stdout or '',
                    'stderr': (exc.stderr or b'').decode(errors='replace') if isinstance(exc.stderr, bytes) else exc.stderr or ''}
        finally:
            # Removes only this invocation's named container, including on timeout.
            subprocess.run(['docker', 'rm', '-f', name], capture_output=True, timeout=15)
