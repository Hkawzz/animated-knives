package com.kawan.butterflyknife.dev;

import com.kawan.butterflyknife.core.KillCounter;
import java.io.File;
import java.nio.file.Files;

/** Regras do contador sem abrir o jogo. Uso: CounterTest PASTA_VAZIA */
public final class CounterTest {
    private static int ok, bad; private static void check(String w, boolean g) { if (g) ok++; else bad++; System.out.println((g ? "ok    " : "FALHA ") + w); }
    private static String say(KillCounter c, String s, double t) { return c.message(s, "mc.exemplo.com", "Jogador1", t, new boolean[1]); }

    public static void main(String[] a) throws Exception {
        File d = new File(a[0]), t = new File(d, "k.properties"), r = new File(d, "k.json"); KillCounter c = new KillCounter(t, r); check("sem avisos " + c.warnings, c.warnings.isEmpty()); check("arquivo de padroes criado", r.isFile());
        String[] valid = {"Vitima1 morreu para Jogador1.", "Vitima1 morreu para Jogador1. KILL FINAL!", "Vitima1 morreu no void para Jogador1.", "Vitima1 morreu no void para Jogador1. KILL FINAL!"};
        check("sem golpe nao conta", say(c, valid[0], 100) == null && c.total("karambit") == 0);
        c.hit("Vitima1", "butterfly", 100); c.hit("Vitima1", "karambit", 101);
        for (int i = 0; i < 4; i++) check("conta: " + valid[i], "karambit".equals(say(c, valid[i], 102)) && c.total("karambit") == i + 1);
        check("faca do penultimo golpe nao soma", c.total("butterfly") == 0);
        check("com cores", say(c, "\u00a7a\u00a7lVitima1\u00a7r \u00a77morreu para \u00a7cJogador1\u00a77. \u00a7b\u00a7lKILL FINAL!", 103) != null && c.total("karambit") == 5);
        String[] no = {"Vitima1 morreu para Outro.", "Jogador1 morreu para Vitima1.", "<Bob> Vitima1 morreu para Jogador1.", "Bob: Vitima1 morreu para Jogador1.", "[VIP] Bob \u00a77\u00bb Vitima1 morreu para Jogador1. KILL FINAL!", "Vitima1 morreu para Jogador1", "Vitima1 morreu para Jogador1. kkk", "Vitima1 morreu para Jogador1.\nVitima1 morreu para Jogador1.", "outro123 morreu para Jogador1.", "Vitima1 morreu."};
        for (String s : no) check("nao conta: " + s.replace("\n", "\\n"), say(c, s, 103) == null && c.total("karambit") == 5);
        check("aos 10 s ainda conta", say(c, valid[0], 111) != null); check("depois de 10 s nao conta", say(c, valid[0], 111.01) == null && c.total("karambit") == 6);
        boolean[] k = new boolean[1]; c.message("x morreu de fome", "h", "Jogador1", 1, k); check("linha desconhecida sinalizada para a depuracao", !k[0]);
        c.flush(); KillCounter e = new KillCounter(t, r); check("total volta do disco", e.total("karambit") == 6 && e.total("butterfly") == 0);
        e.set("karambit", KillCounter.MAX); e.hit("Vitima1", "karambit", 1); say(e, valid[0], 2); check("limite de seis digitos", e.total("karambit") == 999999);
        e.set("butterfly", 3); e.reset(java.util.Collections.singleton("karambit")); check("zerar uma faca nao mexe na outra", e.total("karambit") == 0 && e.total("butterfly") == 3); e.flush();
        KillCounter q = new KillCounter(t, r); int n0 = q.total("eclipse"); q.hit("Vitima_2", "eclipse", 1);
        String[] more = {"Vitima_2 morreu para Jogador1. PRIMEIRA KILL FINAL!", "Vitima_2 morreu para Jogador1. PRIMEIRA KILL!", "Vitima_2 morreu no void para Jogador1. PRIMEIRA KILL!", "Vitima_2 foi jogado no void por Jogador1. KILL FINAL!", "Vitima_2 foi jogado no void por Jogador1.", "Vitima_2\u2726 morreu para Jogador1.", "Vitima_2 morreu para Jogador1+. KILL FINAL!"};
        for (String m : more) check("conta: " + m, say(q, m, 2) != null && q.total("eclipse") == ++n0);
        for (String m : new String[] {"Vitima_2: morreu para Jogador1.", "Bob: Vitima_2 morreu para Jogador1. PRIMEIRA KILL!", "Bob \u00bb Vitima_2 morreu para Jogador1.", "Vitima_2 morreu para Jogador1. PRIMEIRA KILL FINAL! gg", "Vitima_2 morreu no void.", "Vitima_2 morreu. KILL FINAL!"}) check("nao conta: " + m, say(q, m, 2) == null && q.total("eclipse") == n0);
        check("motivo anotado", q.missed == null && say(q, "Outro_1 morreu para Jogador1.", 2) == null && q.missed != null); q.flush();
        String now = new String(Files.readAllBytes(r.toPath()), "UTF-8"); check("arquivo de fabrica tem o padrao novo", now.contains("PRIMEIRA"));
        Files.write(r.toPath(), now.replace(KillCounter.PATTERN, KillCounter.OLD_PATTERN).getBytes("UTF-8")); KillCounter u = new KillCounter(t, r); u.hit("Vitima_2", "eclipse", 1);
        check("arquivo da 2.2 e atualizado", say(u, more[0], 2) != null && new String(Files.readAllBytes(r.toPath()), "UTF-8").equals(now)); u.flush();
        Files.write(r.toPath(), "{\"servers\":[{\"host\":\"outro.net\",\"victim\":2,\"killer\":1,\"patterns\":[\"^(\\\\w+) killed (\\\\w+)$\",\"(\"]},{\"host\":\"*\",\"patterns\":[\"^(\\\\w+) died to (\\\\w+)$\"]}]}".getBytes("UTF-8"));
        KillCounter g = new KillCounter(t, r); g.hit("Bob", "eclipse", 1); check("padrao invalido avisa e nao derruba", g.warnings.size() == 1);
        check("padrao proprio do servidor, ordem trocada", g.message("Jogador1 killed Bob", "play.outro.net", "Jogador1", 2, k) != null); check("servidor com lista propria ignora o *", g.message("Bob died to Jogador1", "outro.net", "Jogador1", 2, k) == null);
        check("os demais usam o *", g.message("Bob died to Jogador1", "mc.exemplo.com", "Jogador1", 2, k) != null); check("dominio parecido nao vale", g.message("Jogador1 killed Bob", "falsooutro.net", "Jogador1", 2, k) == null);
        Files.write(r.toPath(), "{quebrado".getBytes("UTF-8")); KillCounter h = new KillCounter(t, r); h.hit("Vitima1", "eclipse", 1); check("arquivo quebrado usa os de fabrica", h.warnings.size() == 1 && say(h, valid[0], 2) != null); h.flush();
        System.out.println("CONTADOR ok=" + ok + " falhas=" + bad); System.exit(bad == 0 ? 0 : 1);
    }
}
