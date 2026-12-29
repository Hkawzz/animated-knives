package com.kawan.butterflyknife.core;

/** Maquina de estados das animacoes, em tempo real (segundos). Nao conhece o Minecraft. */
public final class Animator {
    private KnifeDef knife; private Clip clip; private double start, blendStart; private float blendLen;
    private Pose from, now; private boolean blocking, wantInspect; private int swing, plays; private boolean gloved;

    public Pose pose() { return now; }
    public String state() { return clip == null ? "" : clip.name; }
    public KnifeDef knife() { return knife; }
    public double started() { return start; }
    public int plays() { return plays; }           // muda a cada animacao iniciada
    /** So para testes e imagens: toca uma animacao pelo nome. */
    public void force(String name, double t) { play(name, t, -1); }

    /** Troca de faca, de item ou recarga: saca de novo. */
    public void draw(KnifeDef k, double t) {
        if (k != knife) { knife = k; now = k.rig.pose(); from = k.rig.pose(); }
        blocking = false; wantInspect = false; play("draw", t, 0);
    }

    public void attack(double t) { wantInspect = false; swing ^= 1; play(swing == 1 ? "attack1" : "attack2", t, -1); }

    public void inspect(double t) {
        if (blocking || clip == null) return;
        if (is("idle") || is("inspect") || is("draw") && t - start > clip.length * .75) play("inspect", t, is("inspect") ? .22f : -1);
        else wantInspect = true;
    }

    public void stopInspect(double t) { wantInspect = false; if (is("inspect")) play("idle", t, .22f); }

    public void block(boolean b, double t) {
        if (b == blocking) return;
        blocking = b; wantInspect = false;
        if (b) play("block", t, -1); else if (is("block")) play("idle", t, .16f);
    }

    /** Mao com ou sem luva: os dedos passam de um ajuste ao outro sem salto. */
    public void gloved(boolean g, double t) { if (g == gloved) return; gloved = g; if (clip != null) { from.set(now); blendStart = t; blendLen = .15f; } }

    private boolean is(String s) { return clip != null && clip.name.equals(s); }

    private void play(String name, double t, float blend) {
        if (clip != null && blend != 0) from.set(now);
        plays++; clip = knife.clips.get(name); start = blendStart = t; blendLen = blend < 0 ? clip.blend : blend;
    }

    public Pose update(double t) {
        if (!clip.loop && t - start >= clip.length) {
            double end = start + clip.length;
            if (blocking) { if (!is("block")) play("block", t, -1); }
            else if (wantInspect) { wantInspect = false; play("inspect", t, -1); }
            else play("idle", Math.max(end, t - .02), .14f);
        }
        knife.sample(clip, (float) (t - start), now, gloved);
        float b = blendLen <= 0 ? 1 : (float) ((t - blendStart) / blendLen);
        if (b < 1) { Pose target = knife.rig.pose(); target.set(now); now.blend(from, target, M.smooth(b)); }
        return now;
    }
}