package com.kawan.butterflyknife.core;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.*;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.*;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.ThreadFactory;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Contador de abates por faca. So le mensagens que o servidor ja mostra no chat; nao envia nada.
 * Um abate vale quando a linha inteira casa com um padrao do servidor, o autor e o jogador deste
 * computador e a vitima levou um golpe de espada dele ha no maximo dez segundos.
 */
public final class KillCounter {
    public static final int MAX = 999999; public static final double WINDOW = 10;
    /** Arquivo inicial. {3,16} e o tamanho de um nick; a linha inteira precisa casar, por isso texto de chat nao conta. */
    /** Padroes de fabrica, como aparecem no JSON. O nick pode ter um simbolo colado (enfeite do servidor). O da 2.2.0 nao conhecia "PRIMEIRA KILL!". */
    public static final String PATTERN = "^(\\\\w{3,16})[^\\\\w\\\\s:<>]{0,2} (?:morreu (?:no void )?para|foi jogado no void por) (\\\\w{3,16})[^\\\\w\\\\s:<>.]{0,2}\\\\.(?: (?:PRIMEIRA )?KILL(?: FINAL)?!)?$", OLD_PATTERN = "^(\\\\w{3,16}) morreu (?:no void )?para (\\\\w{3,16})\\\\.(?: KILL FINAL!)?$";
    static final String DEFAULTS = "{\n"
        + "  \"_ajuda\": \"Cada servidor tem uma lista de padroes (regex Java). A linha inteira, sem codigos de cor, precisa casar. victim e killer dizem qual grupo e quem morreu e quem matou. host: parte final do endereco, ou * para todos os que nao tiverem lista propria.\",\n"
        + "  \"servers\": [\n    {\n      \"host\": \"*\", \"victim\": 1, \"killer\": 2,\n      \"patterns\": [\n"
        + "        \"" + PATTERN + "\"\n      ]\n    }\n  ]\n}\n";

    private static final class Hit { final String knife; final double at; Hit(String k, double t) { knife = k; at = t; } }
    private static final class Rule { String host; int victim, killer; Pattern pattern; }

    private final File totalsFile; private final Properties totals = new Properties(); private final List<Rule> rules = new ArrayList<Rule>();
    private final Map<String, Hit> hits = new HashMap<String, Hit>(); private boolean unreadable;
    public final List<String> warnings = new ArrayList<String>();
    private final ExecutorService io = Executors.newSingleThreadExecutor(new ThreadFactory() { public Thread newThread(Runnable r) { Thread t = new Thread(r, "ButterflyKnife-Abates"); t.setDaemon(true); return t; } });
    private Future<?> pending;
    /** Vitima do ultimo abate do jogador que nao contou por falta de golpe recente de espada; quem le limpa. */
    public String missed;

    public KillCounter(File totalsFile, File rulesFile) {
        this.totalsFile = totalsFile;
        if (totalsFile.isFile()) try { InputStream in = new FileInputStream(totalsFile); try { totals.load(in); } finally { in.close(); } } catch (Exception e) { unreadable = true; warnings.add("totais ilegiveis: " + e); }
        try { if (!rulesFile.isFile()) { File d = rulesFile.getParentFile(); if (d != null) d.mkdirs(); Files.write(rulesFile.toPath(), DEFAULTS.getBytes("UTF-8")); } } catch (IOException e) { warnings.add("padroes nao gravados: " + e); }
        try {
            String s = new String(Files.readAllBytes(rulesFile.toPath()), "UTF-8");
            if (s.contains("\"" + OLD_PATTERN + "\"")) { s = s.replace("\"" + OLD_PATTERN + "\"", "\"" + PATTERN + "\""); try { Files.write(rulesFile.toPath(), s.getBytes("UTF-8")); } catch (IOException e) { warnings.add("padroes nao atualizados: " + e); } }
            parse(s);
        }
        catch (Exception e) { warnings.add("padroes ilegiveis, usando os de fabrica: " + e); rules.clear(); parse(DEFAULTS); }
    }

    private void parse(String s) {
        if (s.startsWith("\ufeff")) s = s.substring(1);                     // Bloco de Notas
        for (JsonElement e : new JsonParser().parse(s).getAsJsonObject().getAsJsonArray("servers")) {
            JsonObject o = e.getAsJsonObject();
            for (JsonElement p : o.getAsJsonArray("patterns")) {
                Rule r = new Rule(); r.host = o.has("host") ? o.get("host").getAsString().trim().toLowerCase(Locale.ROOT) : "*"; r.victim = o.has("victim") ? o.get("victim").getAsInt() : 1; r.killer = o.has("killer") ? o.get("killer").getAsInt() : 2;
                try { r.pattern = Pattern.compile(p.getAsString()); int n = r.pattern.matcher("").groupCount(); if (r.victim < 1 || r.killer < 1 || r.victim > n || r.killer > n) throw new IllegalArgumentException("faltam grupos"); rules.add(r); }
                catch (RuntimeException x) { warnings.add("padrao ignorado: " + x.getMessage()); }
            }
        }
    }

    public static String plain(String s) { return s.replaceAll("(?i)\u00a7[0-9a-z]", "").trim(); }

    /** Golpe de espada do jogador em alguem. Vale o ultimo, para a faca que estava na mao. */
    public void hit(String victim, String knife, double now) {
        for (Iterator<Hit> i = hits.values().iterator(); i.hasNext();) if (now - i.next().at > WINDOW) i.remove();
        hits.put(victim.toLowerCase(Locale.ROOT), new Hit(knife, now));
    }

    /** Le a mensagem. known[0] diz se ela tem o formato de abate; devolve a faca que somou, ou null. */
    public String message(String text, String host, String me, double now, boolean[] known) {
        String s = plain(text), h = host == null ? "" : host.toLowerCase(Locale.ROOT); if (s.length() > 256) return null;
        boolean own = false; for (Rule r : rules) own |= at(r, h);
        for (Rule r : rules) {
            if (own ? !at(r, h) : !r.host.equals("*")) continue;
            Matcher m = r.pattern.matcher(s); if (!m.matches()) continue;
            known[0] = true; String victim = m.group(r.victim), killer = m.group(r.killer);
            if (victim == null || killer == null || !killer.equalsIgnoreCase(me) || victim.equalsIgnoreCase(me)) return null;
            Hit g = hits.get(victim.toLowerCase(Locale.ROOT)); if (g == null || now - g.at > WINDOW) { missed = victim + (g == null ? ": nenhum golpe de espada registrado" : ": ultimo golpe de espada ha " + (int) (now - g.at) + " s"); return null; }
            set(g.knife, total(g.knife) + 1); return g.knife;
        }
        return null;
    }

    private static boolean at(Rule r, String host) { return !r.host.equals("*") && (host.equals(r.host) || host.endsWith("." + r.host)); }

    public int total(String knife) { try { return Math.max(0, Math.min(MAX, Integer.parseInt(totals.getProperty(knife, "0").trim()))); } catch (NumberFormatException e) { return 0; } }

    public void set(String knife, int n) { totals.setProperty(knife, "" + Math.max(0, Math.min(MAX, n))); save(); }

    public void reset(Collection<String> knives) { for (String k : knives) totals.setProperty(k, "0"); save(); }

    /** Grava na hora, em outra thread. Troca o arquivo de uma vez: uma queda no meio nao perde o total anterior. */
    private void save() {
        final Properties p = new Properties(); p.putAll(totals); final boolean keep = unreadable; unreadable = false;
        pending = io.submit(new Runnable() { public void run() {
            try {
                File d = totalsFile.getAbsoluteFile().getParentFile(), t = new File(d, totalsFile.getName() + ".tmp"); d.mkdirs();
                if (keep) Files.copy(totalsFile.toPath(), new File(d, totalsFile.getName() + ".ilegivel").toPath(), StandardCopyOption.REPLACE_EXISTING);
                OutputStream o = new FileOutputStream(t); try { p.store(o, "Kill Counter - total de abates por faca"); } finally { o.close(); }
                Files.move(t.toPath(), totalsFile.toPath(), StandardCopyOption.REPLACE_EXISTING);
            } catch (IOException e) { synchronized (warnings) { warnings.add("total nao gravado: " + e); } }
        } });
    }

    /** Espera a ultima gravacao terminar (ao fechar o jogo). */
    public void flush() { Future<?> f = pending; if (f != null) try { f.get(3, java.util.concurrent.TimeUnit.SECONDS); } catch (Exception e) { /* nada a fazer ao sair */ } }
}
