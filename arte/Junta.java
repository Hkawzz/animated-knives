import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.File;
import javax.imageio.ImageIO;

/** Junta imagens numa so. Uso: Junta SAIDA COLUNAS LARGURA_DA_CELULA arquivo[=rotulo]... */
public class Junta {
    public static void main(String[] a) throws Exception {
        int c = Integer.parseInt(a[1]), w = Integer.parseInt(a[2]), n = a.length - 3;
        BufferedImage f = ImageIO.read(new File(a[3].split("=")[0])); int h = w * f.getHeight() / f.getWidth();
        BufferedImage o = new BufferedImage(c * w, (n + c - 1) / c * h, BufferedImage.TYPE_INT_RGB); Graphics2D g = o.createGraphics();
        g.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BICUBIC); g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        g.setFont(new Font("Segoe UI", Font.BOLD, Math.max(12, w / 32))); int q = g.getFont().getSize();
        for (int i = 0; i < n; i++) {
            String[] p = a[3 + i].split("="); int x = i % c * w, y = i / c * h; g.drawImage(ImageIO.read(new File(p[0])), x, y, w, h, null);
            if (p.length > 1) { g.setColor(new Color(0, 0, 0, 150)); g.fillRect(x, y, g.getFontMetrics().stringWidth(p[1]) + q, q * 3 / 2); g.setColor(Color.WHITE); g.drawString(p[1], x + q / 2, y + q * 9 / 8); }
        }
        ImageIO.write(o, a[0].endsWith("jpg") ? "jpg" : "png", new File(a[0]));
    }
}
