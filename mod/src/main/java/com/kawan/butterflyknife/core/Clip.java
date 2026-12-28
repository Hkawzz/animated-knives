package com.kawan.butterflyknife.core;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * Animacao por keyframes, em segundos. Sem curva indicada, o trecho usa spline cubica monotona:
 * passa pelas chaves sem parar nelas e sem ultrapassar os valores. Curvas: linear, in, out, inout, back, hold.
 * Rotacao: 3 numeros = euler (graus); 6 numeros = direcao da lamina + direcao das costas da mao.
 */
public final class Clip {
    private static final int SPLINE = 0, LINEAR = 1, IN = 2, OUT = 3, INOUT = 4, HOLD = 5, BACK = 6;

    static final class Track {
        int kind, index, n; float[] t; float[][] v; int[] ease;    // kind: 0 pos, 1 rot, 2 canal

        void sample(float time, Pose p) {
            int last = t.length - 1, i = 0;
            float[] out;
            if (time <= t[0]) out = v[0];
            else if (time >= t[last]) out = v[last];
            else {
                while (time >= t[i+1]) i++;
                float h = t[i+1] - t[i], u = (time - t[i]) / h;
                out = new float[n];
                if (ease[i] == SPLINE) {
                    float u2 = u*u, u3 = u2*u;
                    for (int k = 0; k < n; k++)
                        out[k] = (2*u3-3*u2+1)*v[i][k] + (u3-2*u2+u)*h*slope(i, k) + (-2*u3+3*u2)*v[i+1][k] + (u3-u2)*h*slope(i+1, k);
                } else {
                    float e = curve(ease[i], u);
                    if (kind == 1) M.slerp(v[i], 0, v[i+1], 0, e, out, 0);
                    else for (int k = 0; k < n; k++) out[k] = M.lerp(v[i][k], v[i+1][k], e);
                }
            }
            if (kind == 0) System.arraycopy(out, 0, p.pos, index*3, 3);
            else if (kind == 1) { System.arraycopy(out, 0, p.rot, index*4, 4); M.qNormalize(p.rot, index*4); }
            else p.chan[index] = out[0];
        }

        private float slope(int i, int k) {
            if (i == 0 || i == t.length - 1) return 0;
            float h0 = t[i]-t[i-1], h1 = t[i+1]-t[i], d0 = (v[i][k]-v[i-1][k])/h0, d1 = (v[i+1][k]-v[i][k])/h1;
            if (d0 * d1 <= 0) return 0;
            float w1 = 2*h1 + h0, w2 = h1 + 2*h0;                  // Fritsch-Butland
            return (w1 + w2) / (w1/d0 + w2/d1);
        }
    }

    static float curve(int e, float u) {
        switch (e) {
            case IN: return u*u*u;
            case OUT: { float q = 1-u; return 1 - q*q*q; }
            case INOUT: return u < .5f ? 4*u*u*u : 1 - (float) Math.pow(-2*u+2, 3)/2;
            case HOLD: return 0;
            case BACK: { float c = 1.4f, q = u-1; return 1 + (c+1)*q*q*q + c*q*q; }
            default: return u;
        }
    }

    public final String name; public final float length, blend; public final boolean loop;
    private final List<Track> tracks = new ArrayList<Track>();

    Clip(String name, JsonObject o, Rig rig) {
        this.name = name; length = o.get("length").getAsFloat();
        loop = o.has("loop") && o.get("loop").getAsBoolean(); blend = o.has("blend") ? o.get("blend").getAsFloat() : .12f;
        if (o.has("joints")) for (Map.Entry<String, JsonElement> e : o.getAsJsonObject("joints").entrySet()) {
            Integer j = rig.byName.get(e.getKey());
            if (j == null) throw new IllegalArgumentException(name + ": junta desconhecida " + e.getKey());
            JsonObject c = e.getValue().getAsJsonObject();
            if (c.has("pos")) tracks.add(track(0, j, c.getAsJsonArray("pos")));
            if (c.has("rot")) tracks.add(track(1, j, c.getAsJsonArray("rot")));
        }
        if (o.has("channels")) for (Map.Entry<String, JsonElement> e : o.getAsJsonObject("channels").entrySet()) {
            if (!rig.channels.containsKey(e.getKey())) throw new IllegalArgumentException(name + ": canal desconhecido " + e.getKey());
            tracks.add(track(2, rig.channels.get(e.getKey()), e.getValue().getAsJsonArray()));
        }
    }

    private Track track(int kind, int index, JsonArray keys) {
        Track k = new Track(); k.kind = kind; k.index = index; k.n = kind == 0 ? 3 : kind == 1 ? 4 : 1;
        int c = keys.size(); k.t = new float[c]; k.v = new float[c][]; k.ease = new int[c];
        for (int i = 0; i < c; i++) {
            JsonArray a = keys.get(i).getAsJsonArray(); int m = a.size();
            if (a.get(m-1).getAsJsonPrimitive().isString()) { k.ease[i] = ease(a.get(m-1).getAsString()); m--; }
            k.t[i] = a.get(0).getAsFloat(); float[] f = new float[m-1];
            for (int q = 1; q < m; q++) f[q-1] = a.get(q).getAsFloat();
            if (kind == 1) {
                f = f.length == 6 ? M.qBasis(new float[] {f[0],f[1],f[2]}, new float[] {f[3],f[4],f[5]}) : f.length == 4 ? f : M.qEuler(f[0], f[1], f[2]);
                if (i > 0) { float d = 0; for (int q = 0; q < 4; q++) d += f[q]*k.v[i-1][q]; if (d < 0) for (int q = 0; q < 4; q++) f[q] = -f[q]; }
            }
            k.v[i] = f;
            if (i > 0 && k.t[i] <= k.t[i-1]) throw new IllegalArgumentException(name + ": chaves fora de ordem em t=" + k.t[i]);
        }
        return k;
    }

    private static int ease(String s) {
        if (s.equals("linear")) return LINEAR; if (s.equals("in")) return IN; if (s.equals("out")) return OUT;
        if (s.equals("inout")) return INOUT; if (s.equals("hold")) return HOLD; if (s.equals("back")) return BACK;
        if (s.equals("spline")) return SPLINE;
        throw new IllegalArgumentException("curva desconhecida: " + s);
    }

    public void sample(float t, Pose out) {
        if (loop) t %= length;
        for (Track k : tracks) k.sample(t, out);
    }
}