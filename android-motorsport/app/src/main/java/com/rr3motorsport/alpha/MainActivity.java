package com.rr3motorsport.alpha;

import android.app.Activity;
import android.os.Bundle;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

public class MainActivity extends Activity {
    private final int bg = Color.rgb(12, 20, 30);
    private final int panel = Color.rgb(24, 37, 51);
    private final int panel2 = Color.rgb(32, 49, 65);
    private final int accent = Color.rgb(193, 224, 56);
    private final int white = Color.rgb(245, 248, 250);
    private final int muted = Color.rgb(164, 181, 195);

    private EditText nameInput, circuitInput, maxPlayersInput;
    private EditText hypercarCars, lmp2Cars, gt3Cars, raceLengthInput;
    private Spinner qualifyingSpinner, raceModeSpinner;
    private CheckBox hypercarCheck, lmp2Check, gt3Check;
    private TextView resultText;

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Window window = getWindow();
        window.setStatusBarColor(bg);
        window.setNavigationBarColor(bg);
        window.getDecorView().setSystemUiVisibility(0);

        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(dp(18), dp(20), dp(18), dp(28));
        page.setBackgroundColor(bg);
        scroll.addView(page);

        TextView eyebrow = text("RR3 MOTORSPORT  /  ANDROID", 11, accent, true);
        page.addView(eyebrow);
        TextView title = text("RACE CONTROL", 29, white, true);
        title.setPadding(0, dp(5), 0, 0);
        page.addView(title);
        TextView subtitle = text("ALPHA 0.1  •  SESSION CONFIGURATOR", 11, muted, true);
        subtitle.setPadding(0, dp(3), 0, dp(16));
        page.addView(subtitle);

        LinearLayout warning = card();
        TextView warningTitle = text("PROTOTIPO LOCAL", 13, accent, true);
        warning.addView(warningTitle);
        TextView warningBody = text("Esta primera APK permite configurar y guardar una sesión de prueba. Todavía NO crea salas reales ni se conecta a Project Resurrection o al juego.", 13, white, false);
        warningBody.setPadding(0, dp(7), 0, 0);
        warning.addView(warningBody);
        page.addView(warning, bottom(14));

        section(page, "01  ·  CONFIGURACIÓN DE SALA");
        nameInput = field("Nombre de la sala", "IMSA TEST SESSION");
        addField(page, "NOMBRE DEL EVENTO", nameInput);
        circuitInput = field("Circuito (texto de prueba)", "");
        addField(page, "CIRCUITO", circuitInput);
        maxPlayersInput = field("Máximo de pilotos", "22");
        maxPlayersInput.setInputType(2);
        addField(page, "LÍMITE DE PILOTOS", maxPlayersInput);

        section(page, "02  ·  CATEGORÍAS Y COCHES");
        TextView classHint = text("Activa las categorías que compartirán la misma carrera. Añade modelos o IDs permitidos cuando tengas el catálogo del juego.", 12, muted, false);
        classHint.setPadding(0, 0, 0, dp(8));
        page.addView(classHint);

        hypercarCheck = check("HYPERCAR", true);
        lmp2Check = check("LMP2", true);
        gt3Check = check("GT3", true);
        page.addView(classRow(hypercarCheck, "CLASS 1"));
        hypercarCars = field("Modelos o IDs separados por coma", "");
        page.addView(hypercarCars, bottom(9));
        page.addView(classRow(lmp2Check, "CLASS 2"));
        lmp2Cars = field("Modelos o IDs separados por coma", "");
        page.addView(lmp2Cars, bottom(9));
        page.addView(classRow(gt3Check, "CLASS 3"));
        gt3Cars = field("Modelos o IDs separados por coma", "");
        page.addView(gt3Cars, bottom(14));

        section(page, "03  ·  QUALIFYING");
        qualifyingSpinner = spinner(new String[]{"10 minutos", "15 minutos", "20 minutos"});
        addField(page, "DURACIÓN DE CLASIFICACIÓN", qualifyingSpinner);

        section(page, "04  ·  RACE");
        raceModeSpinner = spinner(new String[]{"Por vueltas", "Por tiempo"});
        addField(page, "FORMATO DE CARRERA", raceModeSpinner);
        raceLengthInput = field("Vueltas o minutos", "30");
        raceLengthInput.setInputType(2);
        addField(page, "DURACIÓN", raceLengthInput);

        Button save = button("GUARDAR CONFIGURACIÓN DE PRUEBA", true);
        save.setOnClickListener(v -> saveConfig(false));
        page.addView(save, bottom(10));

        Button copy = button("COPIAR CONFIGURACIÓN JSON", false);
        copy.setOnClickListener(v -> saveConfig(true));
        page.addView(copy, bottom(14));

        resultText = text("La configuración aparecerá aquí.", 12, muted, false);
        resultText.setTypeface(Typeface.MONOSPACE);
        resultText.setPadding(dp(13), dp(13), dp(13), dp(13));
        resultText.setBackground(round(panel, 12));
        page.addView(resultText, bottom(14));

        TextView footer = text("RR3 MOTORSPORT  •  EARLY TEST BUILD", 10, muted, true);
        footer.setGravity(Gravity.CENTER);
        page.addView(footer);

        setContentView(scroll);
    }

    private void saveConfig(boolean copy) {
        try {
            if (!hypercarCheck.isChecked() && !lmp2Check.isChecked() && !gt3Check.isChecked()) {
                Toast.makeText(this, "Activa al menos una categoría.", Toast.LENGTH_LONG).show();
                return;
            }
            int maxPlayers = positiveInt(maxPlayersInput.getText().toString(), 22);
            int duration = qualifyingSpinner.getSelectedItemPosition() == 0 ? 10 :
                    (qualifyingSpinner.getSelectedItemPosition() == 1 ? 15 : 20);
            boolean timed = raceModeSpinner.getSelectedItemPosition() == 1;
            int raceLength = positiveInt(raceLengthInput.getText().toString(), 30);

            JSONObject classes = new JSONObject();
            putClass(classes, "Hypercar", hypercarCheck.isChecked(), hypercarCars.getText().toString());
            putClass(classes, "LMP2", lmp2Check.isChecked(), lmp2Cars.getText().toString());
            putClass(classes, "GT3", gt3Check.isChecked(), gt3Cars.getText().toString());

            JSONObject qualifying = new JSONObject();
            qualifying.put("mode", "time");
            qualifying.put("duration_seconds", duration * 60);

            JSONObject race = new JSONObject();
            race.put("mode", timed ? "time" : "laps");
            race.put(timed ? "duration_minutes" : "laps", raceLength);

            JSONObject grid = new JSONObject();
            JSONArray order = new JSONArray();
            order.put("Hypercar"); order.put("LMP2"); order.put("GT3");
            grid.put("class_order", order);
            grid.put("sort_within_class", "best_valid_lap_ascending");

            JSONObject config = new JSONObject();
            config.put("name", valueOr(nameInput.getText().toString(), "RR3 TEST SESSION"));
            config.put("circuit", valueOr(circuitInput.getText().toString(), "UNSPECIFIED"));
            config.put("private", true);
            config.put("max_players", maxPlayers);
            config.put("classes", classes);
            config.put("qualifying", qualifying);
            config.put("race", race);
            config.put("grid", grid);
            config.put("same_room", true);
            config.put("automatic_transition", true);
            String json = config.toString(2);

            String summary = "CONFIGURACIÓN GUARDADA EN ESTE TELÉFONO\n\n" +
                    "Evento: " + config.getString("name") + "\n" +
                    "Qualifying: " + duration + " min\n" +
                    "Race: " + raceLength + (timed ? " min" : " vueltas") + "\n" +
                    "Parrilla: Hypercar → LMP2 → GT3\n\n" +
                    "JSON:\n" + json +
                    "\n\nNota: los coches aún no están vinculados al catálogo real y no se ha creado una sala online.";
            resultText.setText(summary);

            if (copy) {
                ClipboardManager clipboard = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                clipboard.setPrimaryClip(ClipData.newPlainText("RR3 Motorsport session", json));
                Toast.makeText(this, "JSON copiado.", Toast.LENGTH_SHORT).show();
            } else {
                Toast.makeText(this, "Configuración de prueba guardada.", Toast.LENGTH_SHORT).show();
            }
        } catch (Exception e) {
            Toast.makeText(this, "No se pudo crear la configuración: " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    private void putClass(JSONObject target, String name, boolean enabled, String cars) throws Exception {
        JSONObject item = new JSONObject();
        item.put("enabled", enabled);
        JSONArray list = new JSONArray();
        if (enabled) {
            for (String value : cars.split(",")) {
                String car = value.trim();
                if (!car.isEmpty()) list.put(car);
            }
        }
        item.put("cars", list);
        target.put(name, item);
    }

    private int positiveInt(String value, int fallback) {
        try {
            int number = Integer.parseInt(value.trim());
            return number > 0 ? number : fallback;
        } catch (Exception ignored) {
            return fallback;
        }
    }

    private String valueOr(String value, String fallback) {
        return value == null || value.trim().isEmpty() ? fallback : value.trim();
    }

    private LinearLayout classRow(CheckBox box, String tag) {
        LinearLayout row = new LinearLayout(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setPadding(dp(8), dp(4), dp(8), dp(4));
        row.setBackground(round(panel2, 9));
        row.addView(box, new LinearLayout.LayoutParams(0, dp(42), 1));
        TextView label = text(tag, 10, muted, true);
        row.addView(label);
        return row;
    }

    private CheckBox check(String label, boolean checked) {
        CheckBox box = new CheckBox(this);
        box.setText(label);
        box.setTextColor(white);
        box.setTextSize(13);
        box.setTypeface(Typeface.DEFAULT_BOLD);
        box.setButtonTintList(android.content.res.ColorStateList.valueOf(accent));
        box.setChecked(checked);
        return box;
    }

    private void section(LinearLayout parent, String title) {
        TextView label = text(title, 12, accent, true);
        label.setPadding(0, dp(12), 0, dp(9));
        parent.addView(label);
    }

    private void addField(LinearLayout parent, String label, View input) {
        TextView caption = text(label, 10, muted, true);
        caption.setPadding(dp(2), 0, 0, dp(5));
        parent.addView(caption);
        parent.addView(input, bottom(11));
    }

    private EditText field(String hint, String value) {
        EditText edit = new EditText(this);
        edit.setSingleLine(true);
        edit.setText(value);
        edit.setHint(hint);
        edit.setHintTextColor(Color.rgb(118, 137, 152));
        edit.setTextColor(white);
        edit.setTextSize(14);
        edit.setPadding(dp(13), 0, dp(13), 0);
        edit.setBackground(round(panel, 9));
        return edit;
    }

    private Spinner spinner(String[] values) {
        Spinner spinner = new Spinner(this);
        ArrayAdapter<String> adapter = new ArrayAdapter<String>(this,
                android.R.layout.simple_spinner_item, values);
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        spinner.setAdapter(adapter);
        spinner.setPadding(dp(9), 0, dp(9), 0);
        spinner.setBackground(round(panel, 9));
        return spinner;
    }

    private Button button(String label, boolean primary) {
        Button button = new Button(this);
        button.setText(label);
        button.setTextSize(12);
        button.setTypeface(Typeface.DEFAULT_BOLD);
        button.setAllCaps(false);
        button.setTextColor(primary ? bg : white);
        button.setBackground(round(primary ? accent : panel2, 10));
        button.setPadding(dp(10), dp(8), dp(10), dp(8));
        return button;
    }

    private LinearLayout card() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setPadding(dp(14), dp(14), dp(14), dp(14));
        layout.setBackground(round(panel, 12));
        return layout;
    }

    private TextView text(String value, int size, int color, boolean bold) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        if (bold) view.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        return view;
    }

    private GradientDrawable round(int color, int radius) {
        GradientDrawable shape = new GradientDrawable();
        shape.setColor(color);
        shape.setCornerRadius(dp(radius));
        return shape;
    }

    private LinearLayout.LayoutParams bottom(int margin) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        params.bottomMargin = dp(margin);
        return params;
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
