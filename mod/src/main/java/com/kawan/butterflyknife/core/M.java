package com.kawan.butterflyknife.core;

/** Matematica minima: matrizes 4x4 (coluna) e quaternions (x, y, z, w). */
public final class M {
    private M() {}

    public static float clamp(float v, float a, float b) { return v < a ? a : (v > b ? b : v); }
    public static float lerp(float a, float b, float t) { return a + (b - a) * t; }
    public static float smooth(float t) { t = clamp(t, 0, 1); return t * t * t * (t * (t * 6 - 15) + 10); }

    public static float[] identity() { return new float[] {1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1}; }

    public static float[] mul(float[] a, float[] b) {
        float[] r = new float[16];
        for (int c = 0; c < 4; c++)
            for (int l = 0; l < 4; l++)
                r[c*4+l] = a[l]*b[c*4] + a[4+l]*b[c*4+1] + a[8+l]*b[c*4+2] + a[12+l]*b[c*4+3];
        return r;
    }

    public static float[] translate(float x, float y, float z) {
        float[] m = identity(); m[12] = x; m[13] = y; m[14] = z; return m;
    }

    public static float[] point(float[] m, float x, float y, float z) {
        return new float[] {m[0]*x+m[4]*y+m[8]*z+m[12], m[1]*x+m[5]*y+m[9]*z+m[13], m[2]*x+m[6]*y+m[10]*z+m[14]};
    }

    public static float[] perspective(float fovyDeg, float aspect, float n, float f) {
        float t = (float) (1 / Math.tan(Math.toRadians(fovyDeg) / 2));
        return new float[] {t/aspect,0,0,0, 0,t,0,0, 0,0,(f+n)/(n-f),-1, 0,0,2*f*n/(n-f),0};
    }

    public static float[] qAxis(float x, float y, float z, float deg) {
        double h = Math.toRadians(deg) / 2; float s = (float) Math.sin(h);
        return new float[] {x*s, y*s, z*s, (float) Math.cos(h)};
    }

    public static float[] qMul(float[] a, float[] b) {
        return new float[] {
            a[3]*b[0] + a[0]*b[3] + a[1]*b[2] - a[2]*b[1],
            a[3]*b[1] - a[0]*b[2] + a[1]*b[3] + a[2]*b[0],
            a[3]*b[2] + a[0]*b[1] - a[1]*b[0] + a[2]*b[3],
            a[3]*b[3] - a[0]*b[0] - a[1]*b[1] - a[2]*b[2]};
    }

    /** Euler em graus: guinada (Y), depois arfagem (X), depois rolagem (Z). */
    public static float[] qEuler(float x, float y, float z) {
        return qMul(qMul(qAxis(0,1,0,y), qAxis(1,0,0,x)), qAxis(0,0,1,z));
    }

    /** Orienta o eixo Y local para "y" e o eixo X local o mais perto possivel de "x". */
    public static float[] qBasis(float[] y, float[] x) {
        y = norm(y); float d = dot(x, y);
        x = norm(new float[] {x[0]-y[0]*d, x[1]-y[1]*d, x[2]-y[2]*d});
        float[] z = cross(x, y);
        return qFromAxes(x, y, z);
    }

    public static float[] qFromAxes(float[] x, float[] y, float[] z) {
        float t = x[0] + y[1] + z[2]; float[] q = new float[4];
        if (t > 0) {
            float s = (float) Math.sqrt(t + 1) * 2;
            q[3] = s/4; q[0] = (y[2]-z[1])/s; q[1] = (z[0]-x[2])/s; q[2] = (x[1]-y[0])/s;
        } else if (x[0] > y[1] && x[0] > z[2]) {
            float s = (float) Math.sqrt(1 + x[0] - y[1] - z[2]) * 2;
            q[3] = (y[2]-z[1])/s; q[0] = s/4; q[1] = (y[0]+x[1])/s; q[2] = (z[0]+x[2])/s;
        } else if (y[1] > z[2]) {
            float s = (float) Math.sqrt(1 + y[1] - x[0] - z[2]) * 2;
            q[3] = (z[0]-x[2])/s; q[0] = (y[0]+x[1])/s; q[1] = s/4; q[2] = (z[1]+y[2])/s;
        } else {
            float s = (float) Math.sqrt(1 + z[2] - x[0] - y[1]) * 2;
            q[3] = (x[1]-y[0])/s; q[0] = (z[0]+x[2])/s; q[1] = (z[1]+y[2])/s; q[2] = s/4;
        }
        return q;
    }

    public static float dot(float[] a, float[] b) { return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]; }
    public static float[] cross(float[] a, float[] b) {
        return new float[] {a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]};
    }
    public static float[] norm(float[] a) {
        float l = (float) Math.sqrt(dot(a, a)); if (l < 1e-6f) return new float[] {0, 1, 0};
        return new float[] {a[0]/l, a[1]/l, a[2]/l};
    }

    /** Rotacao de uma matriz sem escala, como quaternion. */
    public static float[] qOf(float[] m) { float[] q = qFromAxes(new float[] {m[0], m[1], m[2]}, new float[] {m[4], m[5], m[6]}, new float[] {m[8], m[9], m[10]}); qNormalize(q, 0); return q; }

    public static float[] invertRigid(float[] m) {
        return new float[] {m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0,
            -(m[0]*m[12] + m[1]*m[13] + m[2]*m[14]), -(m[4]*m[12] + m[5]*m[13] + m[6]*m[14]), -(m[8]*m[12] + m[9]*m[13] + m[10]*m[14]), 1};
    }

    public static void qNormalize(float[] q, int o) {
        float l = (float) Math.sqrt(q[o]*q[o] + q[o+1]*q[o+1] + q[o+2]*q[o+2] + q[o+3]*q[o+3]);
        if (l < 1e-6f) { q[o] = q[o+1] = q[o+2] = 0; q[o+3] = 1; return; }
        for (int i = 0; i < 4; i++) q[o+i] /= l;
    }

    public static void slerp(float[] a, int ao, float[] b, int bo, float t, float[] out, int oo) {
        float d = a[ao]*b[bo] + a[ao+1]*b[bo+1] + a[ao+2]*b[bo+2] + a[ao+3]*b[bo+3];
        float s = d < 0 ? -1 : 1; d = Math.abs(d);
        float wa = 1 - t, wb = t;
        if (d < 0.9995f) {
            double th = Math.acos(d), sn = Math.sin(th);
            wa = (float) (Math.sin((1 - t) * th) / sn); wb = (float) (Math.sin(t * th) / sn);
        }
        for (int i = 0; i < 4; i++) out[oo+i] = a[ao+i]*wa + b[bo+i]*wb*s;
        qNormalize(out, oo);
    }

    public static float[] rigid(float[] q, int o, float tx, float ty, float tz) {
        float x = q[o], y = q[o+1], z = q[o+2], w = q[o+3];
        return new float[] {
            1-2*(y*y+z*z), 2*(x*y+z*w), 2*(x*z-y*w), 0,
            2*(x*y-z*w), 1-2*(x*x+z*z), 2*(y*z+x*w), 0,
            2*(x*z+y*w), 2*(y*z-x*w), 1-2*(x*x+y*y), 0,
            tx, ty, tz, 1};
    }
}