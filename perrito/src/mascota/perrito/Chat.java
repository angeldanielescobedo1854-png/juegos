package com.mascota.perrito;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.Looper;
import android.util.Base64;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/** Ventana para preguntarle a Gemini sobre la captura de la pantalla. */
class Chat {
    private static final String URL_GEMINI =
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent";

    private final Context context;
    private final WindowManager wm;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final JSONArray history = new JSONArray();
    private final String key;
    private String image;
    private LinearLayout panel;
    private TextView answer;
    private EditText question;
    private Button send;

    Chat(Context context, WindowManager wm, String key, Bitmap screen) {
        this.context = context;
        this.wm = wm;
        this.key = key;
        float scale = Math.min(1f, 1600f / Math.max(screen.getWidth(), screen.getHeight()));
        Bitmap small = Bitmap.createScaledBitmap(screen,
                Math.round(screen.getWidth() * scale), Math.round(screen.getHeight() * scale), true);
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        small.compress(Bitmap.CompressFormat.JPEG, 80, out);
        this.image = Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP);
    }

    void open() {
        float d = context.getResources().getDisplayMetrics().density;
        int pad = (int) (14 * d);
        panel = new LinearLayout(context);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(pad, pad, pad, pad);
        GradientDrawable back = new GradientDrawable();
        back.setColor(0xFFFDF5EC);
        back.setCornerRadius(18 * d);
        back.setStroke((int) (2 * d), 0xFFA9683A);
        panel.setBackground(back);

        answer = new TextView(context);
        answer.setTextSize(16);
        answer.setTextColor(0xFF3A241A);
        answer.setTextIsSelectable(true);
        answer.setText("Ya vi tu pantalla. ¿Qué quieres saber?");
        ScrollView scroll = new ScrollView(context);
        scroll.addView(answer);
        panel.addView(scroll, new LinearLayout.LayoutParams(-1,
                (int) (context.getResources().getDisplayMetrics().heightPixels * 0.28f)));

        question = new EditText(context);
        question.setHint("Escribe tu pregunta");
        question.setTextColor(0xFF3A241A);
        question.setHintTextColor(0xFF9A8578);
        question.setMaxLines(3);
        panel.addView(question, new LinearLayout.LayoutParams(-1, -2));

        LinearLayout buttons = new LinearLayout(context);
        buttons.setGravity(Gravity.END);
        Button close = new Button(context);
        close.setText("Cerrar");
        close.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                close();
            }
        });
        send = new Button(context);
        send.setText("Enviar");
        send.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                ask();
            }
        });
        buttons.addView(close);
        buttons.addView(send);
        panel.addView(buttons, new LinearLayout.LayoutParams(-1, -2));

        // con foco (para escribir), sin bloquear los toques fuera de la ventana
        WindowManager.LayoutParams lp = new WindowManager.LayoutParams(
                (int) (context.getResources().getDisplayMetrics().widthPixels * 0.92f), -2,
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL, -3);
        lp.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        lp.y = (int) (48 * d);
        wm.addView(panel, lp);
    }

    void close() {
        if (panel != null) {
            InputMethodManager keyboard =
                    (InputMethodManager) context.getSystemService(Context.INPUT_METHOD_SERVICE);
            keyboard.hideSoftInputFromWindow(panel.getWindowToken(), 0);
            wm.removeView(panel);
            panel = null;
        }
    }

    private void ask() {
        final String text = question.getText().toString().trim();
        if (text.isEmpty()) {
            return;
        }
        final String body;
        try {
            JSONArray parts = new JSONArray();
            if (history.length() == 0) {
                parts.put(new JSONObject().put("inline_data",
                        new JSONObject().put("mime_type", "image/jpeg").put("data", image)));
            }
            parts.put(new JSONObject().put("text", text));
            history.put(new JSONObject().put("role", "user").put("parts", parts));
            body = new JSONObject()
                    .put("system_instruction", new JSONObject().put("parts", new JSONArray().put(
                            new JSONObject().put("text", "Eres un perrito ayudante en el celular. "
                                    + "La imagen es la pantalla de la persona. Responde en español, "
                                    + "breve y claro, sin formato Markdown."))))
                    .put("contents", history)
                    .toString();
        } catch (Exception e) {
            answer.setText("No pude preparar la pregunta.");
            return;
        }
        question.setText("");
        send.setEnabled(false);
        answer.setText("Pensando…");
        new Thread(new Runnable() {
            @Override
            public void run() {
                request(text, body);
            }
        }).start();
    }

    private void request(final String text, String body) {
        String reply = null;
        String error;
        try {
            HttpURLConnection http = (HttpURLConnection) new URL(URL_GEMINI).openConnection();
            http.setConnectTimeout(20000);
            http.setReadTimeout(90000);
            http.setDoOutput(true);
            http.setRequestProperty("Content-Type", "application/json");
            http.setRequestProperty("x-goog-api-key", key);
            try (OutputStream out = http.getOutputStream()) {
                out.write(body.getBytes("UTF-8"));
            }
            int code = http.getResponseCode();
            String response = read(code < 400 ? http.getInputStream() : http.getErrorStream());
            if (code < 400) {
                JSONArray parts = new JSONObject(response).getJSONArray("candidates")
                        .getJSONObject(0).getJSONObject("content").getJSONArray("parts");
                StringBuilder all = new StringBuilder();
                for (int i = 0; i < parts.length(); i++) {
                    JSONObject part = parts.getJSONObject(i);
                    if (!part.optBoolean("thought")) {
                        all.append(part.optString("text"));
                    }
                }
                reply = all.toString();
                error = null;
            } else {
                String detail = new JSONObject(response).getJSONObject("error").optString("message");
                error = code == 429 ? "Se acabó tu cuota de Gemini por ahora. Intenta más tarde."
                        : "Gemini respondió un error (" + code + "): " + detail;
            }
        } catch (Exception e) {
            error = "No pude obtener respuesta. Revisa tu internet e intenta otra vez.";
        }
        final String result = reply;
        final String failure = error;
        main.post(new Runnable() {
            @Override
            public void run() {
                send.setEnabled(true);
                try {
                    if (result != null && !result.isEmpty()) {
                        history.put(new JSONObject().put("role", "model").put("parts",
                                new JSONArray().put(new JSONObject().put("text", result))));
                        answer.setText(result);
                        return;
                    }
                } catch (Exception ignored) {
                }
                if (history.length() > 0) {
                    history.remove(history.length() - 1);
                }
                question.setText(text);
                answer.setText(failure != null ? failure : "Gemini no dio respuesta.");
            }
        });
    }

    private static String read(InputStream in) throws Exception {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buffer = new byte[8192];
        for (int n; (n = in.read(buffer)) > 0; ) {
            out.write(buffer, 0, n);
        }
        in.close();
        return out.toString("UTF-8");
    }
}
