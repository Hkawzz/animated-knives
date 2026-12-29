package com.kawan.butterflyknife.core;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Uma faca lida de knives/ID: esqueleto, malhas, animacoes e lista de skins. */
public final class KnifeDef {
    public String id; public JsonObject names; public Rig rig; public Pose base; public float scale = 1;
    public final Map<String, Clip> clips = new LinkedHashMap<String, Clip>();
    /** Ajustes dos dedos para a mao com luva (gloves/fit/ID.json): abrem o minimo para nao atravessar a faca. */
    public final Map<String, Clip> fit = new LinkedHashMap<String, Clip>();
    public final Map<String, JsonObject> skins = new LinkedHashMap<String, JsonObject>();
    /** Skins em camadas ("layer" no skin.json): cor e aspereza do escovado; metal exposto (cor, aspereza, quanto); verniz; relevo. */
    public final Map<String, float[]> layers = new LinkedHashMap<String, float[]>(); public String detailMap; /** Skins cuja sombra (canal R do material) vem do detail.png da faca. */ public final Set<String> sharedShade = new HashSet<String>();
    public Map<String, float[]> mesh;
    public String normalMap; public Effects fx; public String warning;
    /** Onde o contador de abates fica preso (counter.json): junta e matriz local. Sem o arquivo, a faca nao tem contador. */
    public int counterJoint = -1; public float[] counterAt;

    public static JsonObject json(InputStream in) throws IOException {
        Reader r = new InputStreamReader(in, "UTF-8");
        try { return new JsonParser().parse(r).getAsJsonObject(); } finally { r.close(); }
    }

    /** Une as listas de todos os pacotes de recursos: um pacote pode so acrescentar facas ou skins. */
    static Set<String> ids(Source s, String path, String key) throws IOException {
        Set<String> r = new LinkedHashSet<String>();
        for (InputStream in : s.openAll(path)) for (JsonElement e : json(in).getAsJsonArray(key)) r.add(e.getAsString());
        return r;
    }

    static KnifeDef load(Source s, String id, JsonArray armJoints) throws IOException {
        KnifeDef k = new KnifeDef(); k.id = id; String dir = "knives/" + id + "/";
        JsonObject o = json(s.open(dir + "knife.json")); k.names = o.getAsJsonObject("name");
        k.rig = new Rig(); k.rig.add(armJoints, true); k.rig.add(o.getAsJsonArray("joints"), false);
        if (o.has("held")) { JsonObject g = o.getAsJsonObject("held"); k.heldPos = Rig.floats(g.get("pos")); k.heldRot = Rig.floats(g.get("rot")); }
        k.normalMap = dir + (o.has("normal") ? o.get("normal").getAsString() : "normal.png");
        k.mesh = Obj.load(s.open(dir + (o.has("model") ? o.get("model").getAsString() : "model.obj")));
        JsonObject a = json(s.open(dir + "animations.json"));
        try { Effects fx = Effects.load(s, dir + "effects.json"); if (fx != null) { fx.attach(k.rig, a); k.fx = fx; } }
        catch (RuntimeException e) { k.warning = "effects.json ignorado: " + e; }        // sem efeitos, mas a faca continua
        k.base = k.rig.pose(); JsonObject base = a.getAsJsonObject("base"); base.addProperty("length", 1);
        new Clip("base", base, k.rig).sample(0, k.base);
        for (Map.Entry<String, JsonElement> e : a.getAsJsonObject("clips").entrySet())
            k.clips.put(e.getKey(), new Clip(e.getKey(), e.getValue().getAsJsonObject(), k.rig));
        for (String need : new String[] {"draw", "idle", "attack1", "attack2", "block", "inspect"})
            if (!k.clips.containsKey(need)) throw new IOException(id + ": falta a animacao " + need);
        try {
            for (Map.Entry<String, JsonElement> e : json(s.open("gloves/fit/" + id + ".json")).getAsJsonObject("clips").entrySet()) k.fit.put(e.getKey(), new Clip(e.getKey(), e.getValue().getAsJsonObject(), k.rig));
        } catch (IOException e) { /* faca sem ajuste: usa as animacoes originais tambem com luva */ }
        catch (RuntimeException e) { k.fit.clear(); k.warning = "gloves/fit ignorado: " + e; }
        try {
            JsonObject c = json(s.open(dir + "counter.json")); Integer j = k.rig.byName.get(c.get("joint").getAsString()); if (j == null) throw new IllegalArgumentException("junta desconhecida");
            float[] p = Rig.floats(c.get("pos")), r = Rig.floats(c.get("rot")); float z = c.has("scale") ? c.get("scale").getAsFloat() : 1;
            k.counterAt = M.rigid(M.qBasis(new float[] {r[0], r[1], r[2]}, new float[] {r[3], r[4], r[5]}), 0, p[0], p[1], p[2]); for (int i = 0; i < 12; i++) k.counterAt[i] *= z; k.counterJoint = j;
        } catch (IOException e) { /* faca sem contador */ }
        catch (RuntimeException e) { k.warning = "counter.json ignorado: " + e; }
        for (String sk : ids(s, dir + "skins.json", "skins")) {
            JsonObject j = json(s.open(dir + "skins/" + sk + "/skin.json"));
            if (j.has("layer")) {
                JsonObject l = j.getAsJsonObject("layer"); float[] b = Rig.floats(l.get("brush")), w = Rig.floats(l.get("wear"));
                k.layers.put(sk, new float[] {b[0], b[1], l.get("coat").getAsFloat(), l.get("bump").getAsFloat(), w[0], w[1], w[2], w[3], w[4]}); k.detailMap = dir + "detail.png";
            }
            if (j.has("shade")) { k.sharedShade.add(sk); k.detailMap = dir + "detail.png"; }
            k.skins.put(sk, j);
        }
        if (k.skins.isEmpty()) throw new IOException(id + ": nenhuma skin");
        return k;
    }

    public void sample(Clip c, float t, Pose p, boolean gloved) { p.set(base); c.sample(t, p); Clip f = gloved ? fit.get(c.name) : null; if (f != null) f.sample(c.loop ? t % c.length : t, p); }

    public static String text(JsonObject names, String lang, String fallback) {
        if (names == null) return fallback;
        for (String l : new String[] {lang, "en_US"}) if (l != null && names.has(l)) return names.get(l).getAsString();
        return fallback;
    }

    /** Pose aberta e parada, com a mao na origem: usada fora da primeira pessoa. */
    public Pose held() {
        if (held == null) {
            Pose p = rig.pose(); p.set(base); clips.get("idle").sample(0, p); int h = rig.byName.get("hand");
            for (int i = 0; i < 3; i++) p.pos[h * 3 + i] = p.rot[h * 4 + i] = 0;
            p.rot[h * 4 + 3] = 1;
            if (heldPos != null) {                         // pega propria para terceira pessoa ("held" no knife.json)
                Rig.Joint j = rig.joints.get(rig.byName.get("knife")); float[] r = j.rest, q = M.qMul(new float[] {-r[0], -r[1], -r[2], r[3]}, M.qEuler(heldRot[0], heldRot[1], heldRot[2]));
                for (int i = 0; i < 3; i++) p.pos[j.index * 3 + i] = heldPos[i] - j.pivot[i];
                System.arraycopy(q, 0, p.rot, j.index * 4, 4);
            }
            held = p;
        }
        return held;
    }
    private Pose held; private float[] heldPos, heldRot;
}
