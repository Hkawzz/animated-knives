package com.kawan.butterflyknife.core;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.io.InputStream;
import java.nio.FloatBuffer;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Random;
import java.util.Set;

/**
 * Efeitos de uma faca, lidos do effects.json opcional. A intensidade de cada efeito e um canal "fx.*" da
 * propria animacao: mistura, interrupcao e fim acontecem junto com ela. Tudo e funcao do tempo real.
 */
public final class Effects {
    public static final int GLOW = 0, SWEEP = 1, POWER = 2, TRAIL = 3, PARTICLES = 4, HALO = 5;
    private static final String[] NAMES = {"glow", "sweep", "power", "trail", "particles", "halo"};
    static final int STRIDE = 10, MAX_VERTS = 1200;

    public static final class Sound { public String name; public float pitch = 1; }

    final float[] from, to; final float period, pulse, aura, auraSize;
    private final float[][] path; private final float[] trailA, trailB; final float trailTime; private final float trailPower;
    private final float[][] sparks; private final float[] center; private final float haloRadius, haloBack;
    public final Map<String, Sound> sounds = new LinkedHashMap<String, Sound>();
    private final Set<String> trailClips = new HashSet<String>(); private final int[] chan = new int[NAMES.length]; private int joint;
    private final JsonObject json;

    /** null quando a faca nao tem effects.json. */
    static Effects load(Source s, String path) throws IOException {
        InputStream in;
        try { in = s.open(path); } catch (FileNotFoundException e) { return null; }
        return new Effects(KnifeDef.json(in));
    }

    private Effects(JsonObject o) {
        json = o; JsonObject g = o.getAsJsonObject("glow"), t = o.getAsJsonObject("trail"), p = o.getAsJsonObject("particles"), h = o.getAsJsonObject("halo");
        from = Rig.floats(g.get("from")); to = Rig.floats(g.get("to")); period = num(g, "period", 3.4f); pulse = num(g, "pulse", .3f); aura = num(g, "aura", .1f); auraSize = num(g, "auraSize", 1);
        path = new float[o.has("path") ? Math.min(40, o.getAsJsonArray("path").size()) : 0][];
        for (int i = 0; i < path.length; i++) path[i] = Rig.floats(o.getAsJsonArray("path").get(i));
        trailA = t == null ? null : Rig.floats(t.get("from")); trailB = t == null ? null : Rig.floats(t.get("to")); trailTime = num(t, "seconds", .1f); trailPower = num(t, "strength", .5f);
        center = o.has("center") ? Rig.floats(o.get("center")) : new float[3]; haloRadius = num(h, "radius", 6); haloBack = num(h, "behind", 3);
        sparks = new float[p == null ? 0 : Math.min(60, (int) num(p, "count", 24))][]; Random r = new Random(21);
        float near = num(p, "near", 2.5f), far = num(p, "far", 6), size = num(p, "size", .2f), speed = num(p, "speed", 1), tall = num(p, "height", 7);
        for (int i = 0; i < sparks.length; i++)      // raio, altura, fase, voltas/s, tamanho, cor, fase do brilho
            sparks[i] = new float[] {M.lerp(near, far, r.nextFloat()), (r.nextFloat() * 2 - 1) * tall, r.nextFloat(), speed * (.10f + .16f * r.nextFloat()), size * (.5f + .8f * r.nextFloat()), r.nextFloat(), r.nextFloat()};
        if (o.has("sounds")) for (Map.Entry<String, JsonElement> e : o.getAsJsonObject("sounds").entrySet()) {
            Sound s = new Sound(); JsonObject q = e.getValue().getAsJsonObject(); s.name = q.get("name").getAsString(); s.pitch = num(q, "pitch", 1); sounds.put(e.getKey(), s);
        }
    }

    private static float num(JsonObject o, String k, float def) { return o != null && o.has(k) ? o.get(k).getAsFloat() : def; }

    /** Cria os canais e soma as curvas dos efeitos as animacoes da faca. */
    void attach(Rig rig, JsonObject anims) {
        for (int i = 0; i < NAMES.length; i++) chan[i] = rig.channel("fx." + NAMES[i]);
        joint = rig.byName.get(json.has("joint") ? json.get("joint").getAsString() : "spin");
        if (json.has("base")) copy(json.getAsJsonObject("base"), anims.getAsJsonObject("base"));
        if (json.has("clips")) for (Map.Entry<String, JsonElement> e : json.getAsJsonObject("clips").entrySet()) {
            JsonObject c = anims.getAsJsonObject("clips").getAsJsonObject(e.getKey());
            if (c == null) throw new IllegalArgumentException("efeitos: animacao desconhecida " + e.getKey());
            copy(e.getValue().getAsJsonObject(), c); if (e.getValue().getAsJsonObject().has("trail")) trailClips.add(e.getKey());
        }
    }

    private static void copy(JsonObject src, JsonObject clip) {
        if (!clip.has("channels")) clip.add("channels", new JsonObject());
        for (Map.Entry<String, JsonElement> e : src.entrySet()) clip.getAsJsonObject("channels").add("fx." + e.getKey(), e.getValue());
    }

    public float level(Pose p, int effect) { return p.chan[chan[effect]]; }

    // ------------------------------------------------------------ rastro

    /** Caminho recente da lamina, amostrado a cada 4 ms pela propria animacao: igual em qualquer FPS. */
    public static final class Trail {
        private static final int N = 64; private static final double STEP = .004;
        private final double[] t = new double[N]; private final float[][] v = new float[N][7]; private int head, count; private double last; private KnifeDef owner;

        public void clear() { count = 0; }
        public int size() { return count; }

        /** Substitui animator.update(now): avanca em passos curtos enquanto houver rastro a registrar. */
        public Pose advance(Animator a, double now, boolean on) {
            KnifeDef k = a.knife(); Effects e = k.fx;
            if (k != owner) { owner = k; count = 0; }
            if (e == null || !on || e.trailA == null) { count = 0; last = now; return a.update(now); }
            if (e.trailClips.contains(a.state())) {
                double s = Math.max(Math.max(last, now - .1), a.started()); int n = (int) Math.ceil((now - s) / STEP);
                for (int i = 1; i <= n; i++) record(e, k, a.update(i == n ? now : s + i * STEP), i == n ? now : s + i * STEP);
            }
            last = now;
            while (count > 0 && now - t[(head - count + N) % N] > e.trailTime) count--;
            return a.update(now);
        }

        private void record(Effects e, KnifeDef k, Pose p, double time) {
            float power = e.level(p, TRAIL); if (power <= .004f && count == 0) return;
            float[] m = k.rig.solve(p, M.identity())[e.joint], a = M.point(m, e.trailA[0], e.trailA[1], e.trailA[2]), b = M.point(m, e.trailB[0], e.trailB[1], e.trailB[2]), o = v[head];
            System.arraycopy(a, 0, o, 0, 3); System.arraycopy(b, 0, o, 3, 3); o[6] = Math.max(0, power); t[head] = time; head = (head + 1) % N; if (count < N) count++;
        }
    }

    // ------------------------------------------------------------ geometria (espaco da camera)

    private void color(float u, float[] c) { for (int i = 0; i < 3; i++) c[i] = M.lerp(from[i], to[i], u); }

    private static void vert(FloatBuffer b, float x, float y, float z, float u, float v, float kind, float[] c, float power, float cover) {
        b.put(x).put(y).put(z).put(u).put(v).put(kind).put(c[0] * power).put(c[1] * power).put(c[2] * power).put(cover);
    }

    /** Quadrado virado para a camera. */
    private static void sprite(FloatBuffer b, float x, float y, float z, float s, float kind, float[] c, float power, float cover) {
        vert(b, x-s, y-s, z, -1, -1, kind, c, power, cover); vert(b, x+s, y-s, z, 1, -1, kind, c, power, cover); vert(b, x+s, y+s, z, 1, 1, kind, c, power, cover);
        vert(b, x-s, y-s, z, -1, -1, kind, c, power, cover); vert(b, x+s, y+s, z, 1, 1, kind, c, power, cover); vert(b, x-s, y+s, z, -1, 1, kind, c, power, cover);
    }

    float wave(double now, float u) { return 1 + pulse * (float) Math.sin(2 * Math.PI * (now % period / period) - 2.6 * u); }

    /** Preenche o buffer com todos os efeitos visiveis agora; devolve o numero de vertices. */
    int build(Gfx.Frame f, float[][] world, FloatBuffer b) {
        Pose p = f.pose; float glow = level(p, GLOW), sweep = level(p, SWEEP), power = M.clamp(level(p, POWER), 0, 1), dust = level(p, PARTICLES), halo = level(p, HALO);
        float[] m = world[joint], c = new float[3], o = M.point(m, center[0], center[1], center[2]);
        if (halo > .004f) { color(.5f, c); sprite(b, o[0], o[1], o[2] - haloBack, haloRadius * 2, 3, c, halo, halo); }
        Trail tr = f.trail;
        if (tr != null) for (int i = 1; i < tr.count; i++) {
            int q = (tr.head - i + Trail.N) % Trail.N, r = (q - 1 + Trail.N) % Trail.N;
            float a0 = M.clamp(1 - (float) ((f.time - tr.t[q]) / trailTime), 0, 1), a1 = M.clamp(1 - (float) ((f.time - tr.t[r]) / trailTime), 0, 1);
            float[] s = tr.v[q], z = tr.v[r]; float w0 = a0 * a0 * s[6] * trailPower, w1 = a1 * a1 * z[6] * trailPower; if (w0 + w1 < .004f) continue;
            float[] A = M.point(f.root, s[0], s[1], s[2]), B = M.point(f.root, s[3], s[4], s[5]), C = M.point(f.root, z[0], z[1], z[2]), D = M.point(f.root, z[3], z[4], z[5]), c2 = new float[3];
            color(a0, c); color(a1, c2);                          // ciano junto da lamina, violeta no fim
            vert(b, A[0], A[1], A[2], 0, a0, 2, c, w0, w0); vert(b, B[0], B[1], B[2], 1, a0, 2, c, w0, w0); vert(b, D[0], D[1], D[2], 1, a1, 2, c2, w1, w1);
            vert(b, A[0], A[1], A[2], 0, a0, 2, c, w0, w0); vert(b, D[0], D[1], D[2], 1, a1, 2, c2, w1, w1); vert(b, C[0], C[1], C[2], 0, a1, 2, c2, w1, w1);
        }
        for (int i = 0; i < path.length; i++) {                   // luz suave em volta das linhas
            float u = i / (float) (path.length - 1), d = (u - sweep) / .09f, lit = M.lerp(1, M.clamp(.5f - (u - sweep) / .12f, 0, 1), power);
            float a = aura * (glow * lit * wave(f.time, u) + 2.2f * power * (float) Math.exp(-d * d)); if (a < .004f) continue;
            float[] q = M.point(m, path[i][0], path[i][1], 0); float k = 1 - .9f / Math.max(2, (float) Math.sqrt(M.dot(q, q)));      // um pouco a frente do metal
            color(u, c); sprite(b, q[0] * k, q[1] * k, q[2] * k, auraSize, 0, c, a, a * .35f);
        }
        if (dust > .004f) for (float[] s : sparks) {
            double th = 2 * Math.PI * ((f.time * s[3] + s[2]) % 1); float x = (float) Math.cos(th) * s[0], z = (float) Math.sin(th) * s[0], y = s[1] + z * .28f + .5f * (float) Math.sin(th * 2 + s[6] * 6);
            float tw = .55f + .45f * (float) Math.sin(2 * Math.PI * ((f.time * .7 + s[6]) % 1)), rise = M.lerp(.35f, 1, M.clamp(dust, 0, 1));
            color(s[5], c); sprite(b, o[0] + x * rise, o[1] + y * rise, o[2] + z * rise, s[4] * 3, 1, c, dust * tw, dust * tw * .5f);
        }
        return b.position() / STRIDE;
    }
}
