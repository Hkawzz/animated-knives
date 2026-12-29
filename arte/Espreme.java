import java.awt.image.*; import java.io.*; import java.nio.file.*; import java.util.*; import java.util.concurrent.*; import java.util.zip.*; import javax.imageio.*;
/** Recompacta PNGs sem perda: testa filtros fixos e por linha (soma e entropia) e so grava se ficar menor e identico. Uso: java Espreme pasta... */
public class Espreme {
    static byte[] deflate(byte[] d, int st) { Deflater z = new Deflater(9); z.setStrategy(st); z.setInput(d); z.finish(); ByteArrayOutputStream o = new ByteArrayOutputStream(d.length / 4); byte[] b = new byte[65536]; while (!z.finished()) o.write(b, 0, z.deflate(b)); z.end(); return o.toByteArray(); }
    static void chunk(DataOutputStream o, String t, byte[] d) throws IOException { byte[] n = t.getBytes("US-ASCII"); CRC32 c = new CRC32(); c.update(n); c.update(d); o.writeInt(d.length); o.write(n); o.write(d); o.writeInt((int) c.getValue()); }
    static int[] px(BufferedImage b) { return b.getRGB(0, 0, b.getWidth(), b.getHeight(), null, 0, b.getWidth()); }
    static long[] one(Path p) throws Exception {
        byte[] old = Files.readAllBytes(p); BufferedImage im = ImageIO.read(new ByteArrayInputStream(old)); int w = im.getWidth(), h = im.getHeight(), c = im.getColorModel().hasAlpha() ? 4 : 3, s = w * c; int[] a = px(im);
        byte[][] f = new byte[5][s]; byte[] cur = new byte[s], up = new byte[s]; byte[][] all = new byte[7][(s + 1) * h];
        for (int y = 0; y < h; y++) {
            for (int x = 0, i = 0; x < w; x++) { int q = a[y * w + x]; cur[i++] = (byte) (q >> 16); cur[i++] = (byte) (q >> 8); cur[i++] = (byte) q; if (c == 4) cur[i++] = (byte) (q >>> 24); }
            for (int i = 0; i < s; i++) { int v = cur[i] & 255, l = i < c ? 0 : cur[i - c] & 255, u = up[i] & 255, ul = i < c ? 0 : up[i - c] & 255, e = l + u - ul, pa = Math.abs(e - l), pb = Math.abs(e - u), pc = Math.abs(e - ul);
                f[0][i] = (byte) v; f[1][i] = (byte) (v - l); f[2][i] = (byte) (v - u); f[3][i] = (byte) (v - (l + u) / 2); f[4][i] = (byte) (v - (pa <= pb && pa <= pc ? l : pb <= pc ? u : ul)); }
            int m = 0, n = 0; long bm = Long.MAX_VALUE; double bn = 1e300;
            for (int k = 0; k < 5; k++) { long t = 0; int[] q = new int[256]; for (byte v : f[k]) { t += Math.abs(v); q[v & 255]++; } double g = 0; for (int v : q) if (v > 0) g -= v * Math.log((double) v / s); if (t < bm) { bm = t; m = k; } if (g < bn) { bn = g; n = k; } }
            for (int k = 0; k < 7; k++) { int t = k < 5 ? k : k == 5 ? m : n; all[k][y * (s + 1)] = (byte) t; System.arraycopy(f[t], 0, all[k], y * (s + 1) + 1, s); }
            byte[] t = up; up = cur; cur = t;
        }
        byte[] best = null; for (int k = 0; k < 7; k++) { byte[] d = deflate(all[k], Deflater.DEFAULT_STRATEGY); if (best == null || d.length < best.length) best = d; }
        ByteArrayOutputStream r = new ByteArrayOutputStream(); DataOutputStream o = new DataOutputStream(r); o.write(new byte[] {(byte) 137, 80, 78, 71, 13, 10, 26, 10}); ByteArrayOutputStream hd = new ByteArrayOutputStream(); DataOutputStream e = new DataOutputStream(hd); e.writeInt(w); e.writeInt(h); e.write(new byte[] {8, (byte) (c == 4 ? 6 : 2), 0, 0, 0});
        chunk(o, "IHDR", hd.toByteArray()); chunk(o, "IDAT", best); chunk(o, "IEND", new byte[0]); byte[] nw = r.toByteArray();
        if (nw.length >= old.length || !Arrays.equals(a, px(ImageIO.read(new ByteArrayInputStream(nw))))) return new long[] {old.length, old.length};
        Files.write(p, nw); return new long[] {old.length, nw.length};
    }
    public static void main(String[] a) throws Exception {
        List<Path> l = new ArrayList<Path>(); for (String d : a) Files.walk(Paths.get(d)).filter(p -> p.toString().endsWith(".png")).forEach(l::add);
        ExecutorService x = Executors.newFixedThreadPool(6); List<Future<long[]>> r = new ArrayList<Future<long[]>>(); for (Path p : l) r.add(x.submit(() -> one(p))); long s = 0, t = 0; for (Future<long[]> q : r) { s += q.get()[0]; t += q.get()[1]; } x.shutdown(); System.out.printf("%d PNGs: %.1f -> %.1f MB%n", l.size(), s / 1e6, t / 1e6);
    }
}
