import os, webbrowser, threading
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

SCAN_BLACKLIST = {'System Volume Information', '$Recycle.Bin', 'WinSxS', 'assembly', 'servicing'}

# 安全等级: safe=可清理 caution=谨慎 danger=勿动
FOLDER_DB = {
    # === safe ===
    'Temp': ('safe', '临时文件，可安全清理'),
    'Temporary Internet Files': ('safe', 'IE浏览器缓存'),
    'Cache': ('safe', '缓存文件'),
    'CrashDumps': ('safe', '程序崩溃转储日志'),
    'npm-cache': ('safe', 'npm下载缓存'),
    'pip': ('safe', 'pip下载缓存，自动重建'),
    '__pycache__': ('safe', 'Python字节码缓存'),
    '.gradle': ('safe', 'Gradle构建缓存'),
    'node_modules': ('safe', 'Node模块，npm install可重建'),
    'mozilla': ('safe', 'Firefox浏览器缓存'),
    'Google': ('safe', 'Chrome浏览器缓存'),
    'SodaMusic': ('safe', '汽水音乐缓存'),
    'GamePP': ('safe', '游戏加加加速器，可重装'),
    '360Game5': ('safe', '360游戏大厅缓存'),
    'Battle.net': ('safe', '暴雪战网缓存'),
    'GreenCore7z': ('safe', '7z绿色版缓存'),
    'greencore': ('safe', '绿色软件缓存'),
    'xmind-updater': ('safe', 'XMind更新程序缓存'),
    'xiaohongshu-updater': ('safe', '小红书更新程序残骸'),
    'OpenClaw': ('safe', 'OpenClaw缓存'),
    'com.ccswitch.desktop': ('safe', '桌面切换工具缓存'),
    'ms-playwright': ('safe', 'Playwright测试浏览器'),
    'Recent': ('safe', '快捷方式历史记录'),
    'D3DSCache': ('safe', 'Direct3D着色器缓存'),
    'ShaderCache': ('safe', 'GPU着色器缓存'),
    'GLCache': ('safe', 'OpenGL缓存'),
    # === caution ===
    'kingsoft': ('caution', 'WPS办公软件，可能含文档备份'),
    'Tencent': ('caution', '微信/QQ聊天文件与图片'),
    'QQ': ('caution', 'QQ聊天记录与文件'),
    'WeChat Files': ('caution', '微信聊天文件'),
    'npm': ('caution', 'npm全局包，清理后需重装'),
    'quark-cloud-drive': ('caution', '夸克网盘下载缓存'),
    'baidunetdisk': ('caution', '百度网盘下载缓存'),
    'ZhiYunTranslator': ('caution', '知云文献翻译数据'),
    'NVIDIA': ('caution', 'NVIDIA显卡驱动安装缓存'),
    'JetBrains': ('caution', 'IDE缓存，清理后重建索引'),
    'Code': ('caution', 'VSCode扩展与缓存'),
    'Doubao': ('caution', '豆包AI应用数据'),
    'Orange': ('caution', 'Orange数据挖掘软件'),
    '360Safe': ('caution', '360安全卫士数据'),
    'xwechat': ('caution', '微信数据文件'),
    'Microsoft': ('caution', 'Microsoft应用商店缓存'),
    'Programs': ('caution', '用户安装的程序'),
    'Packages': ('caution', '应用商店应用数据'),
    # === danger ===
    'Windows': ('danger', '系统文件，勿动'),
    'Program Files': ('danger', '系统程序目录'),
    'Program Files (x86)': ('danger', '32位系统程序目录'),
    'ProgramData': ('danger', '应用程序数据'),
    'Users': ('danger', '用户主目录'),
    'System32': ('danger', 'Windows核心系统文件'),
    'WinSxS': ('danger', 'Windows组件存储'),
    'Boot': ('danger', '启动引导文件'),
    'EFI': ('danger', 'UEFI启动分区'),
    'Recovery': ('danger', '系统恢复分区'),
    'AppData': ('danger', '应用程序用户数据'),
    'driver': ('danger', '驱动程序目录'),
    'Drivers': ('danger', '驱动程序'),
    'Fonts': ('danger', '系统字体'),
    'Resources': ('danger', '系统资源文件'),
    'AMD': ('danger', 'AMD显卡驱动'),
    'Intel': ('danger', 'Intel驱动与组件'),
    'Common Files': ('danger', '共享系统组件'),
    'Internet Explorer': ('danger', 'IE浏览器系统组件'),
    'WindowsApp': ('danger', 'UWP应用'),
    '.dotnet': ('danger', '.NET运行时'),
}

def classify(name, path):
    """判断文件夹的安全等级和说明"""
    # 精确匹配文件名
    for key, (level, desc) in FOLDER_DB.items():
        if name == key or name.lower() == key.lower():
            return level, desc
    # 模糊匹配
    lower = name.lower()
    if any(k in lower for k in ['temp', 'cache', 'crashes', 'backup', 'crash', 'log', 'logs']):
        return 'safe', f'{name} 缓存/临时文件'
    if any(k in lower for k in ['download', 'downloads']):
        return 'caution', f'{name} 下载内容，确认后清理'
    return None, None

def scan_dir(path):
    """只扫描一层：获取每个直接子项的大小和说明，不含子目录递归"""
    name = os.path.basename(path) or path
    items = []
    try:
        for entry in os.scandir(path):
            try:
                if entry.name in SCAN_BLACKLIST or entry.name.startswith('.'):
                    continue
                if entry.is_dir(follow_symlinks=False):
                    size = get_dir_size(entry.path)
                    level, desc = classify(entry.name, entry.path)
                    items.append({
                        'name': entry.name, 'path': entry.path.replace('\\', '/'),
                        'size': size, 'size_human': fmt_size(size),
                        'children': [],
                        'level': level or 'none', 'description': desc or '',
                    })
                elif entry.is_file(follow_symlinks=False):
                    size = entry.stat().st_size
                    items.append({
                        'name': entry.name, 'path': entry.path.replace('\\', '/'),
                        'size': size, 'size_human': fmt_size(size),
                        'children': [],
                        'level': 'none', 'description': '',
                    })
            except (PermissionError, OSError):
                continue
    except (PermissionError, OSError):
        return {'name': name, 'path': path, 'size': 0, 'size_human': '无法访问', 'children': [], 'level': 'error', 'description': '', 'safe_sum': 0, 'safe_human': '0 B', 'caution_sum': 0, 'caution_human': '0 B'}

    items.sort(key=lambda x: x['size'], reverse=True)
    total = sum(i['size'] for i in items)
    level, desc = classify(name, path)
    safe_sum = sum(i['size'] for i in items if i['level'] == 'safe')
    caution_sum = sum(i['size'] for i in items if i['level'] == 'caution')
    return {'name': name, 'path': path, 'size': total, 'size_human': fmt_size(total),
            'children': items,
            'level': level or 'none', 'description': desc or '',
            'safe_sum': safe_sum, 'safe_human': fmt_size(safe_sum),
            'caution_sum': caution_sum, 'caution_human': fmt_size(caution_sum)}

def get_dir_size(path):
    """完整递归获取目录大小"""
    total = 0
    try:
        for entry in os.scandir(path):
            try:
                if entry.is_file(follow_symlinks=False):
                    total += entry.stat().st_size
                elif entry.is_dir(follow_symlinks=False):
                    total += get_dir_size(entry.path)
            except (PermissionError, OSError):
                continue
    except (PermissionError, OSError):
        pass
    return total

def fmt_size(n):
    if n == 0: return '0 B'
    if n < 1024: return f'{n} B'
    if n < 1024**2: return f'{n/1024:.1f} KB'
    if n < 1024**3: return f'{n/1024**2:.1f} MB'
    return f'{n/1024**3:.2f} GB'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/scan')
def api_scan():
    target = request.args.get('path', 'C:/')
    if not os.path.exists(target):
        return jsonify({'error': '路径不存在'}), 400
    result = scan_dir(target)
    return jsonify(result)

@app.route('/api/open')
def api_open():
    path = request.args.get('path', '')
    if path and os.path.exists(path):
        os.startfile(path)
        return jsonify({'ok': True})
    return jsonify({'ok': False}), 400

@app.route('/api/delete', methods=['POST'])
def api_delete():
    path = request.json.get('path', '')
    win_path = os.path.abspath(path) if path else ''
    if not path or not os.path.exists(win_path):
        return jsonify({'ok': False, 'error': '路径不存在'}), 400
    dangerous = ['C:/Windows', 'C:/Program Files', 'C:/Program Files (x86)', 'C:/', 'C:/System32']
    for d in dangerous:
        if win_path.lower().startswith(d.lower() + os.sep):
            return jsonify({'ok': False, 'error': '禁止删除系统目录'}), 403
    try:
        import send2trash
        send2trash.send2trash(win_path)
        return jsonify({'ok': True, 'msg': '已移至回收站，可在回收站还原'})
    except Exception as e:
        return jsonify({'ok': False, 'error': f'删除失败，文件可能正在被其他程序占用。\n\n请关闭相关程序（如WPS）后重试。\n\n详情: {e}'}), 500

@app.route('/api/drives')
def api_drives():
    drives = []
    for letter in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
        p = f'{letter}:/'
        if os.path.exists(p):
            try:
                import shutil
                usage = shutil.disk_usage(p)
                drives.append({
                    'letter': letter, 'path': p,
                    'total': usage.total, 'used': usage.used, 'free': usage.free,
                    'total_h': fmt_size(usage.total), 'used_h': fmt_size(usage.used),
                    'free_h': fmt_size(usage.free),
                    'pct': round(usage.used / usage.total * 100, 1) if usage.total else 0,
                })
            except: pass
    return jsonify(drives)

def open_browser():
    webbrowser.open('http://127.0.0.1:5000')

if __name__ == '__main__':
    threading.Timer(1, open_browser).start()
    app.run(host='127.0.0.1', port=5000, debug=False)
