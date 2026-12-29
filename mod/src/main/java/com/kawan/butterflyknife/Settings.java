package com.kawan.butterflyknife;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.Properties;

/** Escolhas do jogador, gravadas a cada troca em config/butterflyknife.properties. */
final class Settings {
    private final File file; private final Properties p = new Properties();

    Settings(File f) {
        file = f;
        if (f.isFile()) try {
            InputStream in = new FileInputStream(f); try { p.load(in); } finally { in.close(); }
        } catch (Exception e) { ButterflyKnifeMod.LOG.warn("Configuracao ilegivel, usando o padrao: " + e); }
        if (!p.containsKey("counter") || !p.containsKey("counterDebug")) { p.setProperty("counter", get("counter", "true")); p.setProperty("counterDebug", get("counterDebug", "false")); }
        if (!p.containsKey("effects") || !p.containsKey("sounds")) { p.setProperty("effects", get("effects", "true")); set("sounds", get("sounds", "true")); }      // ja aparecem no arquivo
    }

    boolean on(String k) { return !"false".equalsIgnoreCase(p.getProperty(k, "true").trim()); }

    String get(String k, String def) { return p.getProperty(k, def); }

    int number(String k, int def) {
        try { return Integer.parseInt(p.getProperty(k, "" + def).trim()); } catch (NumberFormatException e) { return def; }
    }

    void set(String k, String v) {
        p.setProperty(k, v);
        try {
            File dir = file.getParentFile(); if (dir != null) dir.mkdirs();
            OutputStream o = new FileOutputStream(file);
            try { p.store(o, "Butterfly Knife - msaa: 0, 2, 4 ou 8 (antisserrilhado); arm: true/false; effects: brilho e particulas, true/false; sounds: true/false; counter: Kill Counter, true/false; counterDebug: registra no log linhas com 'morreu' nao reconhecidas"); } finally { o.close(); }
        } catch (IOException e) { ButterflyKnifeMod.LOG.warn("Nao foi possivel salvar a escolha: " + e); }
    }
}