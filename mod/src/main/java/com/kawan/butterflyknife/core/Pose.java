package com.kawan.butterflyknife.core;

/** Estado de todas as juntas e canais num instante. */
public final class Pose {
    public final float[] pos, rot, chan;

    Pose(int joints, int channels) { pos = new float[joints*3]; rot = new float[joints*4]; chan = new float[channels]; }

    public void set(Pose o) {
        System.arraycopy(o.pos, 0, pos, 0, pos.length); System.arraycopy(o.rot, 0, rot, 0, rot.length); System.arraycopy(o.chan, 0, chan, 0, chan.length);
    }

    /** this = from -> to. Canais usam a volta mais curta (diferenca reduzida a +-180). */
    public void blend(Pose from, Pose to, float t) {
        for (int i = 0; i < pos.length; i++) pos[i] = M.lerp(from.pos[i], to.pos[i], t);
        for (int i = 0; i < rot.length; i += 4) M.slerp(from.rot, i, to.rot, i, t, rot, i);
        for (int i = 0; i < chan.length; i++) {
            float d = from.chan[i] - to.chan[i]; d -= 360f * Math.round(d / 360f);
            chan[i] = to.chan[i] + d * (1 - t);
        }
    }
}