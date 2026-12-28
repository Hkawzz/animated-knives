package com.kawan.butterflyknife.core;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Esqueleto: braco + faca. Cada junta tem pivo, rotacao de repouso e, se quiser, um eixo movido por um canal. */
public final class Rig {
    public static final class Joint {
        public String name, mesh; public int index, parent = -1, driver = -1;
        public float[] pivot = {0,0,0}, rest = {0,0,0,1}, axis = {0,0,1}, aim; public float gain = 1, offset, aimTwist = 1;
        public boolean arm, hinge;
    }

    public final List<Joint> joints = new ArrayList<Joint>();
    public final Map<String, Integer> byName = new LinkedHashMap<String, Integer>();
    public final Map<String, Integer> channels = new LinkedHashMap<String, Integer>();

    public void add(JsonArray list, boolean arm) {
        for (JsonElement e : list) {
            JsonObject o = e.getAsJsonObject(); Joint j = new Joint();
            j.name = o.get("name").getAsString(); j.arm = arm; j.index = joints.size();
            j.mesh = o.has("mesh") ? o.get("mesh").getAsString() : j.name;
            if (o.has("parent")) {
                Integer p = byName.get(o.get("parent").getAsString());
                if (p == null) throw new IllegalArgumentException("junta pai inexistente em " + j.name);
                j.parent = p;
            }
            if (o.has("pivot")) j.pivot = floats(o.get("pivot"));
            if (o.has("hinge")) { j.pivot = floats(o.get("hinge")); j.hinge = true; }   // gira no pino sem deslocar a malha
            if (o.has("rest")) { float[] r = floats(o.get("rest")); j.rest = M.qEuler(r[0], r[1], r[2]); }
            if (o.has("axis")) j.axis = M.norm(floats(o.get("axis")));
            if (o.has("aim")) j.aim = floats(o.get("aim"));
            if (o.has("aimTwist")) j.aimTwist = o.get("aimTwist").getAsFloat();
            if (o.has("gain")) j.gain = o.get("gain").getAsFloat();
            if (o.has("offset")) j.offset = o.get("offset").getAsFloat();
            if (o.has("channel")) j.driver = channel(o.get("channel").getAsString());
            byName.put(j.name, j.index); joints.add(j);
        }
    }

    public int channel(String n) {
        Integer i = channels.get(n);
        if (i == null) { i = channels.size(); channels.put(n, i); }
        return i;
    }

    static float[] floats(JsonElement e) {
        JsonArray a = e.getAsJsonArray(); float[] f = new float[a.size()];
        for (int i = 0; i < f.length; i++) f[i] = a.get(i).getAsFloat();
        return f;
    }

    /** Matrizes de cada junta em espaco de camera. */
    public float[][] solve(Pose p, float[] root) {
        float[][] w = new float[joints.size()][];
        for (Joint j : joints) {
            float[] par = j.parent < 0 ? root : w[j.parent]; int i = j.index;
            float[] q = M.qMul(j.rest, new float[] {p.rot[i*4], p.rot[i*4+1], p.rot[i*4+2], p.rot[i*4+3]});
            if (j.driver >= 0) q = M.qMul(q, M.qAxis(j.axis[0], j.axis[1], j.axis[2], j.offset + j.gain * p.chan[j.driver]));
            float[] m = M.mul(par, M.rigid(q, 0, j.pivot[0] + p.pos[i*3], j.pivot[1] + p.pos[i*3+1], j.pivot[2] + p.pos[i*3+2]));
            if (j.hinge) m = M.mul(m, M.translate(-j.pivot[0], -j.pivot[1], -j.pivot[2]));
            if (j.aim != null) m = aim(j, m, root);
            w[i] = m;
        }
        return w;
    }

    /** Antebraco: o eixo +Z local aponta para o cotovelo, fixo na camera. */
    private static float[] aim(Joint j, float[] m, float[] root) {
        float[] e = M.point(root, j.aim[0], j.aim[1], j.aim[2]);
        float[] z = M.norm(new float[] {e[0]-m[12], e[1]-m[13], e[2]-m[14]});
        float k = j.aimTwist;                        // quanto do giro da mao passa para o antebraco
        float[] x = {m[0]*k + (1-k), m[1]*k, m[2]*k};
        float[] y = M.norm(M.cross(z, x)); x = M.cross(y, z);
        return new float[] {x[0],x[1],x[2],0, y[0],y[1],y[2],0, z[0],z[1],z[2],0, m[12],m[13],m[14],1};
    }

    public Pose pose() {
        Pose p = new Pose(joints.size(), channels.size());
        for (int i = 0; i < joints.size(); i++) p.rot[i*4+3] = 1;
        return p;
    }
}