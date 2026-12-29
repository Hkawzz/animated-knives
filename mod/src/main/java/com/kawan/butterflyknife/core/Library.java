package com.kawan.butterflyknife.core;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.util.LinkedHashMap;
import java.util.Map;
import javax.imageio.ImageIO;

/** Tudo o que vem de arquivos, ja lido para a memoria. Imutavel: recarregar cria outra. */
public final class Library {
    public final Map<String, KnifeDef> knives = new LinkedHashMap<String, KnifeDef>();
    public final Map<String, String> errors = new LinkedHashMap<String, String>();
    public final Map<String, GloveDef> gloves = new LinkedHashMap<String, GloveDef>(); public final Map<String, GloveDef.Tint> tints = new LinkedHashMap<String, GloveDef.Tint>();
    public Map<String, float[]> armClassic, armSlim, counter; public JsonObject view; public Image env; public String vsh, fsh, fxVsh, fxFsh;

    public static final class Image { public int w, h; public ByteBuffer rgba; }

    public static Library load(Source s) throws IOException {
        Library l = new Library();
        l.view = KnifeDef.json(s.open("view.json"));
        JsonArray arm = KnifeDef.json(s.open("arm/arm.json")).getAsJsonArray("joints");
        l.armClassic = Obj.load(s.open("arm/classic.obj")); l.armSlim = Obj.load(s.open("arm/slim.obj"));
        l.env = image(s.open("env.png")); l.vsh = text(s.open("shaders/knife.vsh")); l.fsh = text(s.open("shaders/knife.fsh")); l.fxVsh = text(s.open("shaders/fx.vsh")); l.fxFsh = text(s.open("shaders/fx.fsh"));
        for (String id : KnifeDef.ids(s, "knives/index.json", "knives")) {
            try { l.knives.put(id, KnifeDef.load(s, id, arm)); }
            catch (Exception e) { l.errors.put(id, e.toString()); }     // uma faca quebrada nao derruba as outras
        }
        l.gloves.putAll(GloveDef.load(s, arm, l.tints, l.errors));        // luva com erro: fica a mao de sempre
        try { l.counter = Obj.load(s.open("counter/model.obj")); } catch (Exception e) { l.errors.put("counter", e.toString()); }      // sem contador, facas normais
        if (l.knives.isEmpty()) throw new IOException("nenhuma faca carregada: " + l.errors);
        return l;
    }

    public static String text(InputStream in) throws IOException {
        ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] b = new byte[8192];
        try { for (int n; (n = in.read(b)) > 0;) o.write(b, 0, n); } finally { in.close(); }
        return new String(o.toByteArray(), "UTF-8");
    }

    public static Image image(InputStream in) throws IOException {
        BufferedImage b;
        try { b = ImageIO.read(in); } finally { in.close(); }
        if (b == null) throw new IOException("imagem invalida");
        Image i = new Image(); i.w = b.getWidth(); i.h = b.getHeight(); i.rgba = ByteBuffer.allocateDirect(i.w * i.h * 4);
        int[] row = new int[i.w]; byte[] o = new byte[i.w * 4];
        for (int y = 0; y < i.h; y++) {
            b.getRGB(0, y, i.w, 1, row, 0, i.w);
            for (int x = 0; x < i.w; x++) { int p = row[x]; o[x*4] = (byte) (p >> 16); o[x*4+1] = (byte) (p >> 8); o[x*4+2] = (byte) p; o[x*4+3] = (byte) (p >> 24); }
            i.rgba.put(o);
        }
        ((java.nio.Buffer) i.rgba).flip();
        return i;
    }
}