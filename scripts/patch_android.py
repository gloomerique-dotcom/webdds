"""Runs in the cloud build after `npx cap add android`.
Landscape only, full screen under the camera cut-out, no white bars, hidden navigation bar, our icon.
Every step is tolerant: if a file looks different in a future Capacitor version, the step is skipped and reported."""
import json, os, re, shutil

ROOT = 'android/app/src/main'
RES = ROOT + '/res'
BG = '#2A2320'

def edit(path, fn):
    if not os.path.exists(path):
        print('SKIP (not found):', path); return
    s = open(path, encoding='utf-8').read()
    n = fn(s)
    if n != s:
        open(path, 'w', encoding='utf-8').write(n); print('patched:', path)
    else:
        print('unchanged:', path)

# 1) landscape only (both directions, follows the sensor)
def orient(s):
    if 'screenOrientation' in s: return s
    return s.replace('<activity', '<activity\n            android:screenOrientation="sensorLandscape"', 1)
edit(ROOT + '/AndroidManifest.xml', orient)

# 2) a dark window instead of white bars, content under the camera cut-out, no status bar
os.makedirs(RES + '/values', exist_ok=True)
open(RES + '/values/duodecim_colors.xml', 'w', encoding='utf-8').write(
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="duodecim_bg">%s</color>\n</resources>\n' % BG)
ITEMS = '''
        <item name="android:windowFullscreen">true</item>
        <item name="android:windowBackground">@color/duodecim_bg</item>
        <item name="android:statusBarColor">@color/duodecim_bg</item>
        <item name="android:navigationBarColor">@color/duodecim_bg</item>
        <item name="android:windowLightStatusBar">false</item>
        <item name="android:windowLightNavigationBar">false</item>
        <item name="android:windowLayoutInDisplayCutoutMode">shortEdges</item>'''
def theme(s):
    if 'duodecim_bg' in s: return s
    return re.sub(r'(<style name="AppTheme\.NoActionBar"[^>]*>)', lambda m: m.group(1) + ITEMS, s, count=1)
edit(RES + '/values/styles.xml', theme)

# 3) hide the navigation bar (a swipe from the edge brings it back); runs on every window focus
def activity():
    try:
        app_id = json.load(open('capacitor.config.json'))['appId']
    except Exception:
        print('SKIP MainActivity: no appId'); return
    path = '%s/java/%s/MainActivity.java' % (ROOT, app_id.replace('.', '/'))
    if not os.path.exists(path):
        print('SKIP (not found):', path); return
    old = open(path, encoding='utf-8').read()
    if 'IMMERSIVE_STICKY' in old:
        print('unchanged:', path); return
    m = re.search(r'^package\s+[\w.]+;', old, re.M)
    pkg = m.group(0) if m else 'package %s;' % app_id
    open(path, 'w', encoding='utf-8').write(pkg + '''

import android.os.Bundle;
import android.view.View;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        hideBars();
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) hideBars();
    }

    private void hideBars() {
        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_LAYOUT_STABLE
            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            | View.SYSTEM_UI_FLAG_FULLSCREEN
            | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }
}
''')
    print('patched:', path)
activity()

# 4) our icon (copies every png from ./icons into the matching res folders)
if os.path.isdir('icons'):
    for d in sorted(os.listdir('icons')):
        src, dst = os.path.join('icons', d), os.path.join(RES, d)
        if os.path.isdir(src):
            os.makedirs(dst, exist_ok=True)
            for f in os.listdir(src):
                if f.endswith('.png'):
                    shutil.copy(os.path.join(src, f), os.path.join(dst, f))
            print('icons copied to', dst)
    edit(RES + '/values/ic_launcher_background.xml',
         lambda s: re.sub(r'#[0-9A-Fa-f]{6,8}', '#B9B4AB', s))
