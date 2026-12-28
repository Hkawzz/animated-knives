#version 120
// Luz dos efeitos: soma cor e cobre pouco o fundo, para continuar legivel de dia sem clarear a tela.
varying vec3 vShape;               // tipo: 0 luz difusa, 1 particula, 2 rastro, 3 halo de eclipse
varying vec4 vColor;
uniform float uTime;
uniform vec3 uFrom, uTo;
void main() {
    vec2 p = vShape.xy; vec3 c = vColor.rgb; float a, cover = vColor.a;
    if (vShape.z < 0.5) { float r = dot(p, p); a = max(exp(-4.0 * r) - 0.0183, 0.0); }
    else if (vShape.z < 1.5) { float r = dot(p, p); a = max(exp(-26.0 * r) * 1.3 + 0.28 * exp(-5.0 * r) - 0.002, 0.0) * smoothstep(1.0, 0.7, r); c = mix(c, vec3(max(c.r, max(c.g, c.b))), 0.55 * exp(-40.0 * r)); }
    else if (vShape.z < 2.5) { a = smoothstep(0.0, 0.85, p.x) * 0.75 + 0.9 * smoothstep(0.80, 0.97, p.x) * p.y; a *= smoothstep(1.0, 0.985, p.x); cover *= 0.45; }
    else {
        float r = length(p) * 2.0, g = atan(p.y, p.x), power = vColor.a;
        float rays = 0.75 + 0.25 * sin(g * 5.0 + uTime * 0.7) * sin(g * 3.0 - uTime * 0.43);
        float rim = exp(-pow((r - 1.0) / 0.026, 2.0)), corona = step(1.0, r) * exp(-(r - 1.0) * 5.2) * rays + step(r, 1.0) * exp(-(1.0 - r) * 16.0) * 0.8;
        float bead = exp(-(pow(p.x * 2.0 - 0.72, 2.0) + pow(p.y * 2.0 - 0.69, 2.0)) * 55.0);        // "anel de diamante"
        vec3 hue = mix(uFrom, uTo, 0.5 + 0.5 * cos(g - 0.8));
        c = hue * (corona * 0.62 + rim * 0.95) + vec3(0.85, 0.95, 1.0) * bead * 1.1;
        c *= power * smoothstep(2.0, 1.5, r); a = 1.0;
        cover = power * (0.42 * smoothstep(1.02, 0.95, r) + 0.45 * (rim + corona * 0.6)) * smoothstep(2.0, 1.5, r);
    }
    gl_FragColor = vec4(c * a, clamp(cover * a, 0.0, 1.0));
}