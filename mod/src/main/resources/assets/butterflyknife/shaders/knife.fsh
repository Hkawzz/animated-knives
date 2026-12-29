#version 120
// Metal/rugosidade com ambiente pre-filtrado, luz do mundo (lightmap do jogo) e sombra de contato.
varying vec3 vPos, vNormal;
varying vec2 vUv;
uniform sampler2D uColor, uMaterial, uNormal, uEnv, uLightmap;
uniform mat3 uViewToWorld;
uniform vec2 uLight;
uniform vec3 uTint, uCapA, uCapB;
uniform float uExposure, uGrip;
uniform int uMode;                 // 0 faca, 1 pele, 2 pele + camada externa, 3 manga (com recorte), 4 visor do contador
uniform float uDigits[6], uPulse;  // segmentos acesos de cada digito (+128 = zero a esquerda, apagado) e pulso do abate

#ifdef GLOW                        // so para facas com effects.json
uniform sampler2D uGlow;           // R linha de energia, G posicao do anel (0) a ponta (1), B luz que cai no metal
uniform vec4 uFx;                  // brilho, posicao da onda, forca da onda, pulsacao
uniform float uPhase;
uniform vec3 uFrom, uTo;
#endif

#ifdef LAYER                       // skins em camadas: detalhe comum da faca + desenho e material da skin
uniform sampler2D uDetail;         // R escovado, G desgaste das quinas, B sombra
uniform vec4 uLayer, uWear;        // escovado na cor e na aspereza, verniz, relevo; cor e aspereza do metal exposto
uniform float uWorn;
#endif

#ifdef GLOVE                       // cor aplicada por mascara: dominante, secundaria, neutra e linha
uniform vec3 uPalette[4];
#endif

const float PI = 3.14159265;

vec3 strip(vec2 uv, float s) {
    float v = (s + clamp(uv.y, 0.5 / 128.0, 1.0 - 0.5 / 128.0)) / 6.0;
    return pow(texture2D(uEnv, vec2(uv.x, v)).rgb, vec3(2.4)) * 8.0;
}

vec2 dirUv(vec3 d) { return vec2(atan(d.x, d.z) / (2.0 * PI), acos(clamp(d.y, -1.0, 1.0)) / PI); }

vec3 envSpec(vec3 d, float rough) {
    float l = clamp(rough * 5.0, 0.0, 4.0), f = floor(l);
    vec2 uv = dirUv(d);
    return mix(strip(uv, f), strip(uv, min(f + 1.0, 4.0)), l - f);
}

float capsule(vec3 p) {
    vec3 ab = uCapB - uCapA;
    float t = clamp(dot(p - uCapA, ab) / max(dot(ab, ab), 1e-4), 0.0, 1.0);
    return length(p - uCapA - ab * t);
}

float bar(vec2 p, vec2 a, vec2 b) { vec2 d = b - a; return length(p - a - d * clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0)) - 0.021; }

// Visor: seis digitos de sete segmentos, com os apagados levemente visiveis e um halo em volta dos acesos
vec3 digits(vec2 uv) {
    vec2 p = vec2(uv.x * 2.04 - 1.02, 0.265 - uv.y * 0.53); p.x -= p.y * 0.10;
    float i = clamp(floor(p.x / 0.315 + 3.0), 0.0, 5.0), m = 0.0; p.x -= (i - 2.5) * 0.315;
    for (int k = 0; k < 6; k++) if (float(k) == i) m = uDigits[k];
    float weak = step(128.0, m); m -= 128.0 * weak;
    const float W = 0.083, H = 0.168, g = 0.030; float on = 9.0, off = 9.0;
    for (int k = 0; k < 7; k++) {
        float s = k == 1 || k == 2 ? W : -W, d;
        if (k == 0 || k == 3 || k == 6) { float y = k == 0 ? H : k == 3 ? -H : 0.0; d = bar(p, vec2(-W + g, y), vec2(W - g, y)); }
        else d = k == 1 || k == 5 ? bar(p, vec2(s, g), vec2(s, H - g)) : bar(p, vec2(s, -g), vec2(s, -H + g));
        if (mod(floor(m / exp2(float(k))), 2.0) > 0.5) on = min(on, d); else off = min(off, d);
    }
    float aa = max(fwidth(p.y) + abs(dFdx(uv.x)) + abs(dFdy(uv.x)), 0.004) * 0.8;
    float power = mix(1.0, 0.05, weak) * (1.0 + 1.6 * uPulse);
    vec3 hue = mix(vec3(0.16, 1.0, 0.78), vec3(0.85, 1.0, 0.97), uPulse * 0.8);
    float scan = 0.92 + 0.08 * sin(p.y * 420.0) * smoothstep(0.02, 0.006, aa);
    return hue * (power * scan * (smoothstep(aa, -aa, on) * 1.7 + 0.16 * exp(-max(on, 0.0) * 26.0)) + 0.022 * smoothstep(aa, -aa, off) + 0.010 + 0.16 * uPulse);
}

void main() {
    vec3 N = normalize(vNormal), V = normalize(-vPos), base;
    float sheen = 0.0, emit = 0.0, ao = 1.0, rough = 0.78, metal = 0.0, d = capsule(vPos);
    if (uMode == 0) {
#ifdef GLOVE
        vec4 c = texture2D(uColor, vUv), m = texture2D(uMaterial, vUv);
        base = (uPalette[0] * (1.0 - c.b) + uPalette[3] * c.b) * c.g + (uPalette[1] * c.b + uPalette[2] * (1.0 - c.b)) * (1.0 - c.g);
        float lum = c.r * 2.0, tone = dot(base, vec3(0.35, 0.5, 0.15));
        // desgaste: clareia o que e escuro e suja o que e claro, para aparecer em todas as cores
        base = mix(base, mix(base, vec3(0.50, 0.47, 0.43), 0.62), c.a);
        base = clamp(base * lum + (lum - 1.0) * 0.045 * (1.0 - tone), 0.0, 1.0); sheen = m.a;
#else
        vec4 c = texture2D(uColor, vUv); base = c.rgb; emit = 1.0 - c.a;      // alfa abaixo de 1 = parte que brilha sozinha
        vec3 m = texture2D(uMaterial, vUv).rgb;
#endif
        ao = m.r; rough = m.g; metal = m.b;
#ifdef LAYER
        // skins em camadas so existem na faca (uMode 0); o braco usa o mesmo programa
        vec3 dt = texture2D(uDetail, vUv).rgb; float tex = 1.0 / 2048.0, worn = dt.g * uWorn;
        vec2 slope = vec2(texture2D(uMaterial, vUv + vec2(tex, 0.0)).r - texture2D(uMaterial, vUv - vec2(tex, 0.0)).r, texture2D(uMaterial, vUv + vec2(0.0, tex)).r - texture2D(uMaterial, vUv - vec2(0.0, tex)).r);
        ao = mix(dt.b, 1.0, 0.08); base *= (1.0 + uLayer.x * (dt.r - 0.5) * 2.0) * (1.0 - 0.35 * (1.0 - smoothstep(0.25, 0.8, dt.b)));
        rough = clamp(rough + uLayer.y * (dt.r - 0.5) * 2.0, 0.05, 1.0);
        base = mix(base, uWear.rgb, worn); rough = mix(rough, uWear.a, worn); metal = mix(metal, 1.0, worn); emit *= 1.0 - worn;
#endif
        vec3 dp1 = dFdx(vPos), dp2 = dFdy(vPos);
        vec2 du1 = dFdx(vUv), du2 = dFdy(vUv);
        vec3 p2 = cross(dp2, N), p1 = cross(N, dp1);
        vec3 T = p2 * du1.x + p1 * du2.x, B = p2 * du1.y + p1 * du2.y;
        float k = max(dot(T, T), dot(B, B));
        vec3 n = texture2D(uNormal, vUv).xyz * 2.0 - 1.0;
#ifdef LAYER
        n.xy -= slope * uLayer.w; n = normalize(n);
#endif
        if (k > 1e-20) N = normalize((T * n.x + B * n.y) * inversesqrt(k) + N * n.z);
        ao *= mix(1.0, smoothstep(0.6, 4.6, d), 0.62 * uGrip);
    } else if (uMode == 4) {
        base = vec3(0.10, 0.11, 0.12); rough = 0.16;
    } else {
        vec4 c = texture2D(uColor, vUv);
        if (uMode == 3 && c.a < 0.5) discard;
        if (uMode == 2) { vec4 o = texture2D(uColor, vUv + vec2(0.0, 0.25)); c.rgb = mix(c.rgb, o.rgb, step(0.5, o.a)); }
        base = c.rgb;
        ao *= mix(1.0, smoothstep(0.5, 2.7, d), 0.60);
    }
    base = pow(base * uTint, vec3(2.2));
    float nv = clamp(dot(N, V), 0.001, 1.0);
    // brilho especular suavizado onde a normal varia dentro do pixel
    vec3 dn = fwidth(N); rough = clamp(sqrt(rough * rough + min(dot(dn, dn) * 0.35, 0.16)), 0.05, 1.0);
    vec3 f0 = mix(vec3(0.04), base, metal);
    vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
    float a004 = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
    vec2 ab = vec2(-1.04, 1.04) * a004 + r.zw;
    vec3 Nw = uViewToWorld * N, R = uViewToWorld * reflect(-V, N);
    float so = clamp(pow(nv + ao, exp2(-16.0 * rough - 1.0)) - 1.0 + ao, 0.0, 1.0);
    vec3 diff = base * (1.0 - metal) * strip(dirUv(Nw), 5.0) * ao;
    // rebatedores presos a camera: dao ao metal as faixas claras e escuras de uma foto de estudio
    vec3 Rv = reflect(-V, N); float w = 0.10 + rough * 0.9;
    float softbox = smoothstep(-w, w, Rv.y - 0.30 + Rv.x * 0.35) * smoothstep(-w, w, 0.86 - Rv.y) + 0.6 * smoothstep(-w, w, Rv.x - 0.55) * smoothstep(-w, w, 0.25 - Rv.y);
    vec3 refl = envSpec(R, rough) * mix(1.0, 0.62, metal) + vec3(1.35, 1.34, 1.30) * softbox * metal;
    vec3 spec = refl * (f0 * ab.x + ab.y) * so;
    // luz principal, presa a camera: garante leitura do volume em qualquer direcao
    vec3 L = normalize(vec3(-0.45, 0.80, 0.42)), H = normalize(L + V);
    float nl = max(dot(N, L), 0.0), nh = max(dot(N, H), 0.0), a2 = rough * rough * rough * rough;
    float D = a2 / (PI * pow(nh * nh * (a2 - 1.0) + 1.0, 2.0) + 1e-5);
    float kk = rough * rough * 0.5, G = 0.25 / ((nl * (1.0 - kk) + kk) * (nv * (1.0 - kk) + kk));
    vec3 F = f0 + (1.0 - f0) * pow(1.0 - max(dot(V, H), 0.0), 5.0);
    float shade = mix(0.35, 1.0, ao);
    diff += base * (1.0 - metal) * nl * 0.55 * shade;
    spec += min(F * D * G, vec3(6.0)) * nl * 1.1 * shade;
#ifdef GLOVE                       // fibras do tecido: brilho difuso no contorno
    float fz = pow(1.0 - nv, 3.0);
    spec = spec * (1.0 - 0.75 * sheen) + sheen * fz * (0.20 + base * 0.55) * strip(dirUv(Nw), 5.0) * ao;
    diff *= 1.0 - 0.18 * sheen * nv;
#endif
#ifdef LAYER
    if (uMode == 0) {                  // verniz transparente por cima: reflexo nitido, sem o relevo de baixo
        float fc = (0.04 + 0.96 * pow(1.0 - nv, 5.0)) * uLayer.z; vec3 Rs = uViewToWorld * reflect(-V, N);
        diff *= 1.0 - fc; spec = spec * (1.0 - fc) + envSpec(Rs, 0.04) * fc * so + vec3(1.2) * pow(nh, 900.0) * uLayer.z * shade + softbox * 0.10 * uLayer.z;
    }
#endif
    vec3 light = pow(texture2D(uLightmap, uLight).rgb, vec3(2.0));
    vec3 c = (diff + spec) * light * uExposure;
    if (uMode > 0 && uMode < 4) {                  // pele e manga: cor fiel a skin, so com sombreado (sem estourar)
        float s = (dot(strip(dirUv(Nw), 5.0), vec3(0.3, 0.6, 0.1)) * ao + nl * 0.55 * shade) * uExposure;
        c = base * light * 1.02 * (1.0 - exp(-1.5 * s)) + spec * light * 0.25;
        gl_FragColor = vec4(pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2)), 1.0);
        return;
    }
    c += base * emit * (4.0 + 6.0 * uPulse);
    if (uMode == 4) c += digits(vUv);
#ifdef GLOW
    vec3 g = texture2D(uGlow, vUv).rgb;
    float lit = uFx.x * mix(1.0, smoothstep(0.06, -0.06, g.g - uFx.y), uFx.z) * (1.0 + uFx.w * sin(uPhase - 2.6 * g.g));
    float front = (g.g - uFx.y) / 0.075; lit += 2.4 * uFx.z * exp(-front * front);
    c += pow(mix(uFrom, uTo, g.g), vec3(2.2)) * (g.r * 2.0 + g.b * 0.16) * lit;
#endif
    c = (c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14);
    gl_FragColor = vec4(pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2)), 1.0);
}