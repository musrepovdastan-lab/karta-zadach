package io.github.musrepovdastanlab.taskmap;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import org.json.JSONObject;

/**
 * Shows the page stored inside the app. The page itself goes online only for sync, over WebSocket.
 * New versions of the page are downloaded from the site and checked by hash, so the APK rarely has to be reinstalled.
 * The address of the page never changes, and neither does the place where the browser engine keeps its data.
 */
public class MainActivity extends Activity {
    private static final String HOST = "taskmap.local";
    private static final int OPEN = 1, SAVE = 2, CAMERA = 3;
    /** Version of this shell. Raise it together with MIN_NATIVE in build.py when the page needs something new from it. */
    private static final int NATIVE = 2;
    private static final String SITE = "https://musrepovdastan-lab.github.io/task-map/";
    private static final String APK = "https://github.com/musrepovdastan-lab/task-map/releases/latest/download/task-map.apk";
    private WebView web;
    private ValueCallback<Uri[]> picker;
    private String toSave;
    private PermissionRequest asking;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        choosePage();
        web = new WebView(this);
        web.setBackgroundColor(getColor(R.color.ground));
        setContentView(web);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setTextZoom(100);
        s.setMediaPlaybackRequiresUserGesture(false);
        web.setOverScrollMode(WebView.OVER_SCROLL_NEVER);
        web.addJavascriptInterface(new Bridge(), "TaskMapApp");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                if (HOST.equals(r.getUrl().getHost()) && "/".equals(r.getUrl().getPath())) {
                    try {
                        return new WebResourceResponse("text/html", "utf-8", openPage());
                    } catch (IOException e) { /* falls through to the empty reply */ }
                }
                return new WebResourceResponse("text/plain", "utf-8", 404, "Not found", null, new ByteArrayInputStream(new byte[0]));
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return !HOST.equals(r.getUrl().getHost());
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(PermissionRequest r) {
                boolean camera = r.getResources().length == 1 && PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(r.getResources()[0]);
                if (!camera || !HOST.equals(r.getOrigin().getHost())) {
                    r.deny();
                } else if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {
                    r.grant(r.getResources());
                } else {
                    if (asking != null) asking.deny();
                    asking = r;
                    requestPermissions(new String[]{Manifest.permission.CAMERA}, CAMERA);
                }
            }

            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (picker != null) picker.onReceiveValue(null);
                picker = cb;
                Intent i = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
                try {
                    startActivityForResult(i, OPEN);
                } catch (RuntimeException e) {
                    picker = null;
                    return false;
                }
                return true;
            }
        });
        web.loadUrl("https://" + HOST + "/");
    }

    private SharedPreferences prefs() { return getSharedPreferences("page", MODE_PRIVATE); }

    private File pageFile() { return new File(getFilesDir(), "page.html"); }

    private int apkBuild() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionCode;
        } catch (PackageManager.NameNotFoundException e) {
            return 0;
        }
    }

    /** A downloaded page is used while it is newer than the APK. If it failed to start twice, the page from the APK comes back. */
    private void choosePage() {
        SharedPreferences p = prefs();
        int build = p.getInt("build", 0), tries = p.getInt("tries", 0);
        if (build == 0) return;
        if (build <= apkBuild() || tries >= 2 || !pageFile().exists()) {
            p.edit().putInt("build", 0).putInt("tries", 0).commit();
            pageFile().delete();
        } else {
            p.edit().putInt("tries", tries + 1).commit();
        }
    }

    private InputStream openPage() throws IOException {
        if (prefs().getInt("build", 0) > 0 && pageFile().exists()) return new FileInputStream(pageFile());
        return getAssets().open("index.html");
    }

    private static byte[] download(String url, int limit) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(15000);
        c.setReadTimeout(30000);
        c.setUseCaches(false);
        try (InputStream in = c.getInputStream()) {
            if (c.getResponseCode() != 200) throw new IOException("HTTP " + c.getResponseCode());
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[16384];
            for (int n; (n = in.read(buf)) > 0; ) {
                out.write(buf, 0, n);
                if (out.size() > limit) throw new IOException("Too large");
            }
            return out.toByteArray();
        } finally {
            c.disconnect();
        }
    }

    private void tell(String js) { runOnUiThread(() -> web.evaluateJavascript(js, null)); }

    private synchronized void lookForUpdate() {
        try {
            JSONObject v = new JSONObject(new String(download(SITE + "version.json?t=" + System.currentTimeMillis(), 10000), StandardCharsets.UTF_8));
            int build = v.getInt("build"), have = Math.max(apkBuild(), prefs().getInt("build", 0));
            if (build > have && v.getInt("minNative") > NATIVE) {
                tell("window.taskMapUpdate&&window.taskMapUpdate(" + build + ",true)");
                return;
            }
            if (build > have) {
                byte[] page = download(SITE + "index.html?b=" + build, 8000000);
                StringBuilder hash = new StringBuilder();
                for (byte b : MessageDigest.getInstance("SHA-256").digest(page)) hash.append(String.format("%02x", b));
                if (!hash.toString().equals(v.getString("sha256"))) throw new IOException("Wrong hash");
                File tmp = new File(getFilesDir(), "page.tmp");
                try (FileOutputStream out = new FileOutputStream(tmp)) {
                    out.write(page);
                    out.getFD().sync();
                }
                if (!tmp.renameTo(pageFile())) throw new IOException("Cannot save");
                prefs().edit().putInt("build", build).putInt("tries", 0).commit();
                have = build;
            }
            tell("window.taskMapFound&&window.taskMapFound(" + have + ")");
        } catch (Exception e) {
            tell("window.taskMapFound&&window.taskMapFound(-1)");
        }
    }

    private class Bridge {
        /** The page has started, so it is good. */
        @JavascriptInterface
        public void ready() { prefs().edit().putInt("tries", 0).apply(); }

        @JavascriptInterface
        public void check() { new Thread(MainActivity.this::lookForUpdate).start(); }

        @JavascriptInterface
        public void download() {
            runOnUiThread(() -> {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(APK)));
                } catch (RuntimeException e) { /* no browser */ }
            });
        }

        @JavascriptInterface
        public void save(String name, String text) {
            runOnUiThread(() -> {
                toSave = text;
                Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                        .setType("application/json").putExtra(Intent.EXTRA_TITLE, name);
                startActivityForResult(i, SAVE);
            });
        }
    }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        Uri uri = result == RESULT_OK && data != null ? data.getData() : null;
        if (code == OPEN && picker != null) {
            picker.onReceiveValue(uri == null ? null : new Uri[]{uri});
            picker = null;
        } else if (code == SAVE && uri != null && toSave != null) {
            try (OutputStream out = getContentResolver().openOutputStream(uri, "wt")) {
                out.write(toSave.getBytes(StandardCharsets.UTF_8));
            } catch (IOException | RuntimeException e) {
                android.widget.Toast.makeText(this, "Could not save the file", android.widget.Toast.LENGTH_LONG).show();
            }
            toSave = null;
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] names, int[] results) {
        super.onRequestPermissionsResult(code, names, results);
        if (code != CAMERA || asking == null) return;
        if (results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED) asking.grant(asking.getResources());
        else asking.deny();
        asking = null;
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("!!(window.taskMapBack&&window.taskMapBack())", r -> {
            if (!"true".equals(r)) moveTaskToBack(true);
        });
    }

    @Override
    protected void onPause() { super.onPause(); web.onPause(); }

    @Override
    protected void onResume() { super.onResume(); web.onResume(); }
}
