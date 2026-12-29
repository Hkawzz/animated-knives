package com.kawan.butterflyknife.dev;

import com.kawan.butterflyknife.core.*;
import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.*;
import java.nio.ByteBuffer;
import java.util.*;
import javax.imageio.ImageIO;
import org.lwjgl.BufferUtils;
import org.lwjgl.opengl.*;

/**
 * Folhas de contato sem abrir o jogo. Uso: Viewer ASSETS SKIN.png SAIDA PEDIDO...
 * PEDIDO = faca:skin:clipe:t1,t2,...[:dia|noite[:LxA]]  (tempo "a/b/n" = n instantes de a ate b)
 * Variaveis: VER_LUVA=modelo:cor, VER_NOME=nome do arquivo, VER_ABATES=n, VER_PULSO=0..1, VER_FOV=graus, VER_RECORTE=x,y,l,a (fracoes da imagem)
 */
public final class Viewer {
    public static void main(String[] a) throws Exception {
        final File dir = new File(a[0]);
        Source src = new Source() {
            public InputStream open(String p) throws IOException { return new BufferedInputStream(new FileInputStream(new File(dir, p))); }
            public List<InputStream> openAll(String p) throws IOException { return Collections.singletonList(open(p)); }
        };
        Pbuffer pb = new Pbuffer(3200, 1800, new PixelFormat(8, 24, 0), null, null); pb.makeCurrent();
        Library lib = Library.load(src);
        for (Map.Entry<String, String> e : lib.errors.entrySet()) System.out.println("ERRO " + e);
        Gfx g = new Gfx(lib, src, 4);
        Library.Image sk = Library.image(new FileInputStream(a[1])); int skin = tex(sk.w, sk.h, sk.rgba);
        int day = tex(1, 1, color(255, 255, 255)), night = tex(1, 1, color(52, 56, 78)); boolean slim = a[1].contains("slim");
        String[] lv = System.getenv("VER_LUVA") == null ? null : System.getenv("VER_LUVA").split(":"); GloveDef glove = lv == null ? null : lib.gloves.get(lv[0]);
        for (int i = 3; i < a.length; i++) {
            String[] p = a[i].split(":"); KnifeDef k = lib.knives.get(p[0]); Clip c = k.clips.get(p[2]); float[] ts = times(p[3]);
            boolean dark = p.length > 4 && p[4].equals("noite"); int w = 480, h = 270;
            if (p.length > 5) { w = Integer.parseInt(p[5].split("x")[0]); h = Integer.parseInt(p[5].split("x")[1]); }
            while (!g.prepare(k, p[1])) Thread.sleep(5);
            if (System.getenv("VER_ABATES") != null) while (!g.prepareCounter()) Thread.sleep(5);
            while (glove != null && !g.prepare(glove)) Thread.sleep(5);
            if (System.getenv("VER_FOV") != null) g.fov = Float.parseFloat(System.getenv("VER_FOV"));
            String[] rc = System.getenv("VER_RECORTE") == null ? new String[] {"0", "0", "1", "1"} : System.getenv("VER_RECORTE").split(","); int cx = (int) (w * Float.parseFloat(rc[0])), cy = (int) (h * Float.parseFloat(rc[1])), W = w, H = h; w = (int) (w * Float.parseFloat(rc[2])); h = (int) (h * Float.parseFloat(rc[3]));
            int cols = Math.min(ts.length, Math.max(1, 1920 / w)), rows = (ts.length + cols - 1) / cols;
            BufferedImage out = new BufferedImage(cols * w, rows * h, BufferedImage.TYPE_INT_RGB); Graphics2D d = out.createGraphics();
            for (int n = 0; n < ts.length; n++) {
                Gfx.Frame f = new Gfx.Frame(); f.knife = k; f.pose = k.rig.pose(); k.sample(c, ts[n], f.pose, glove != null);
                if (k.fx != null) {                    // com efeitos: toca de verdade, para o rastro e as transicoes aparecerem
                    Animator an = new Animator(); an.gloved(glove != null, 0); an.draw(k, 990); an.update(995); an.update(999); if (!p[2].equals("idle")) an.force(p[2], 1000);
                    f.trail = new Effects.Trail(); f.time = 1000 + ts[n]; for (double u = 1000; u < f.time; u += 1 / 90.) f.trail.advance(an, u, true); f.pose = f.trail.advance(an, f.time, true);
                    f.effects = System.getenv("VER_SEM_EFEITOS") == null;
                }
                if (System.getenv("VER_ABATES") != null) { f.kills = Integer.parseInt(System.getenv("VER_ABATES")); f.pulse = System.getenv("VER_PULSO") == null ? 0 : Float.parseFloat(System.getenv("VER_PULSO")); }
                f.glove = glove; if (glove != null) f.tint = lib.tints.get(lv[1]); f.skinTex = skin; f.lightmapTex = dark ? night : day; f.slim = slim;
                double y = Math.toRadians(-30); float s = (float) Math.sin(y), q = (float) Math.cos(y); f.viewToWorld = new float[] {q, 0, -s, 0, 1, 0, s, 0, q};
                GL11.glViewport(0, 0, W, H); if (dark) GL11.glClearColor(.05f, .06f, .10f, 1); else GL11.glClearColor(.50f, .66f, .86f, 1);
                GL11.glClear(GL11.GL_COLOR_BUFFER_BIT); g.render(f, p[1]);
                int e = GL11.glGetError(); if (e != 0) System.out.println("GL erro " + e);
                d.drawImage(read(W, H).getSubimage(cx, cy, w, h), n % cols * w, n / cols * h, null); d.setColor(dark ? Color.WHITE : Color.BLACK);
                d.drawString(String.format(Locale.ROOT, "%.2fs", ts[n]), n % cols * w + 6, n / cols * h + 14);
            }
            File o = System.getenv("VER_NOME") != null ? new File(a[2], System.getenv("VER_NOME") + (i > 3 ? "_" + (i - 3) : "") + ".png") : new File(a[2], p[0] + "_" + p[1] + "_" + p[2] + (dark ? "_noite" : "") + ".png");
            o.getParentFile().mkdirs(); ImageIO.write(out, "png", o); System.out.println(o.getName());
        }
        pb.destroy(); System.exit(0);
    }

    static float[] times(String s) {
        if (s.contains("/")) {
            String[] p = s.split("/"); float a = Float.parseFloat(p[0]), b = Float.parseFloat(p[1]); float[] r = new float[Integer.parseInt(p[2])];
            for (int i = 0; i < r.length; i++) r[i] = a + (b - a) * i / Math.max(1, r.length - 1);
            return r;
        }
        String[] p = s.split(","); float[] r = new float[p.length]; for (int i = 0; i < r.length; i++) r[i] = Float.parseFloat(p[i]); return r;
    }

    static BufferedImage read(int w, int h) {
        ByteBuffer b = BufferUtils.createByteBuffer(w * h * 4); GL11.glReadPixels(0, 0, w, h, GL11.GL_RGBA, GL11.GL_UNSIGNED_BYTE, b);
        BufferedImage im = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { int q = (y * w + x) * 4; im.setRGB(x, h - 1 - y, (b.get(q) & 255) << 16 | (b.get(q + 1) & 255) << 8 | b.get(q + 2) & 255); }
        return im;
    }

    static ByteBuffer color(int r, int g, int b) { ByteBuffer o = BufferUtils.createByteBuffer(4); o.put((byte) r).put((byte) g).put((byte) b).put((byte) -1).flip(); return o; }

    static int tex(int w, int h, ByteBuffer b) {
        int t = GL11.glGenTextures(); GL11.glBindTexture(GL11.GL_TEXTURE_2D, t);
        GL11.glTexImage2D(GL11.GL_TEXTURE_2D, 0, GL11.GL_RGBA8, w, h, 0, GL11.GL_RGBA, GL11.GL_UNSIGNED_BYTE, b);
        GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MIN_FILTER, GL11.GL_NEAREST); GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MAG_FILTER, GL11.GL_NEAREST); return t;
    }
}
