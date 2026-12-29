package com.kawan.butterflyknife.core;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.io.IOException;
import java.util.LinkedHashMap;
import java.util.Map;

/** Um modelo de luva (gloves/ID): malha com pesos e texturas-base. As cores ficam em gloves/colors.json e valem para todos. */
public final class GloveDef {
    public static final int STRIDE = 14, MAX_BONES = 32;         // posicao, normal, uv, 3 ossos, 3 pesos
    public String id; public JsonObject names; public Map<String, float[]> mesh; public Skeleton skeleton; public float armShift;

    /** Uma cor: tons dominante, secundario, neutro e da linha das costuras (sRGB), aplicados pelas mascaras da textura. */
    public static final class Tint {
        public final String id; public final JsonObject names; public final float[] rgb = new float[12];
        Tint(String id, JsonObject o) {
            this.id = id; names = o.getAsJsonObject("name"); String[] k = {"primary", "secondary", "neutral", "thread"};
            for (int i = 0; i < 4; i++) { int c = Integer.parseInt(o.get(k[i]).getAsString().substring(1), 16); for (int j = 0; j < 3; j++) rgb[i * 3 + j] = (c >> 16 - 8 * j & 255) / 255f; }
        }
    }

    /** Ossos da luva: juntas do braco, ou a meia rotacao entre duas delas, para a dobra nao perder volume. */
    public static final class Skeleton {
        private final int[] a, b; private final float[][] inverse; public final int count;

        Skeleton(JsonObject o, JsonArray armJoints) {
            Rig rig = new Rig(); rig.add(armJoints, true); JsonArray l = o.getAsJsonArray("bones"); count = l.size(); a = new int[count]; b = new int[count]; inverse = new float[count][];
            if (count > MAX_BONES) throw new IllegalArgumentException("ossos demais: " + count);
            for (int i = 0; i < count; i++) {
                JsonElement e = l.get(i); boolean half = e.isJsonArray(); a[i] = joint(rig, half ? e.getAsJsonArray().get(0) : e); b[i] = half ? joint(rig, e.getAsJsonArray().get(1)) : -1;
            }
            Pose p = rig.pose(); JsonObject bind = o.getAsJsonObject("bind");      // pose em que a malha foi modelada
            for (Map.Entry<String, JsonElement> e : bind.getAsJsonObject("channels").entrySet()) { Integer c = rig.channels.get(e.getKey()); if (c != null) p.chan[c] = e.getValue().getAsFloat(); }
            float[] forearm = null; int fi = rig.byName.get("forearm");
            for (Map.Entry<String, JsonElement> e : bind.getAsJsonObject("joints").entrySet()) {
                int j = rig.byName.get(e.getKey()); float[] r = Rig.floats(e.getValue()), q = M.qEuler(r[0], r[1], r[2]);
                if (j == fi) forearm = q; System.arraycopy(q, 0, p.rot, j * 4, 4);
            }
            float[][] w = rig.solve(p, M.identity());
            if (forearm != null) { float[] v = rig.joints.get(fi).pivot; w[fi] = M.rigid(forearm, 0, v[0], v[1], v[2]); }      // sem a mira para o cotovelo
            for (int i = 0; i < count; i++) inverse[i] = M.invertRigid(bone(i, w));
        }

        private static int joint(Rig r, JsonElement e) { Integer i = r.byName.get(e.getAsString()); if (i == null) throw new IllegalArgumentException("osso desconhecido: " + e); return i; }

        private float[] bone(int i, float[][] w) {
            float[] m = w[a[i]]; if (b[i] < 0) return m; float[] n = w[b[i]], p = M.qOf(m), q = M.qOf(n), r = new float[4]; M.slerp(p, 0, q, 0, .5f, r, 0); return M.rigid(r, 0, n[12], n[13], n[14]);
        }

        /** Matrizes que levam a malha da pose de modelagem para a pose atual. */
        public float[][] pose(float[][] world) { float[][] o = new float[count][]; for (int i = 0; i < count; i++) o[i] = M.mul(bone(i, world), inverse[i]); return o; }
    }

    static Map<String, GloveDef> load(Source s, JsonArray armJoints, Map<String, Tint> tints, Map<String, String> errors) {
        Map<String, GloveDef> r = new LinkedHashMap<String, GloveDef>();
        try {
            for (Map.Entry<String, JsonElement> e : KnifeDef.json(s.open("gloves/colors.json")).entrySet()) tints.put(e.getKey(), new Tint(e.getKey(), e.getValue().getAsJsonObject()));
            Skeleton k = new Skeleton(KnifeDef.json(s.open("gloves/rig.json")), armJoints);
            for (String id : KnifeDef.ids(s, "gloves/index.json", "gloves")) {
                try {
                    GloveDef g = new GloveDef(); g.id = id; g.skeleton = k; JsonObject o = KnifeDef.json(s.open("gloves/" + id + "/glove.json")); g.names = o.getAsJsonObject("name");
                    g.armShift = o.has("armShift") ? o.get("armShift").getAsFloat() : 0; g.mesh = Obj.loadSkinned(s.open("gloves/" + id + "/model.obj")); r.put(id, g);
                } catch (Exception e) { errors.put("luva " + id, e.toString()); }
            }
        } catch (IOException e) { errors.put("luvas", e.toString()); } catch (RuntimeException e) { errors.put("luvas", e.toString()); }
        if (tints.isEmpty()) r.clear();
        return r;
    }
}
