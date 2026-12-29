package com.kawan.butterflyknife;

import com.kawan.butterflyknife.core.KnifeDef;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import net.minecraft.client.gui.GuiButton;
import net.minecraft.client.gui.GuiScreen;
import net.minecraft.client.gui.GuiYesNo;
import net.minecraft.client.resources.I18n;

/** Opcoes do contador: ligar, zerar (sempre com confirmacao) e depuracao. O jogo continua rodando atras. */
final class CounterScreen extends GuiScreen {
    private final KnifeView view;

    CounterScreen(KnifeView v) { view = v; }

    private static String t(String k, Object... a) { return I18n.format("butterflyknife.counter." + k, a); }
    private String name(KnifeDef k) { return KnifeDef.text(k.names, mc.gameSettings.language, k.id); }
    private int top() { return Math.max(24, height / 2 - 88); }

    @Override public void initGui() {
        buttonList.clear(); int x = width / 2 - 100, y = top() + 24 + view.knives().size() * 11 + 8;
        buttonList.add(new GuiButton(0, x, y, t(view.counterOn() ? "on" : "off")));
        buttonList.add(new GuiButton(1, x, y + 22, t("reset", name(view.current()))));
        buttonList.add(new GuiButton(2, x, y + 44, t("resetAll")));
        buttonList.add(new GuiButton(3, x - 20, y + 66, 240, 20, t(view.counterDebug() ? "debugOn" : "debugOff")));
        buttonList.add(new GuiButton(4, x, y + 92, I18n.format("gui.done")));
    }

    @Override protected void actionPerformed(GuiButton b) {
        if (b.id == 0) view.counterOn(!view.counterOn());
        else if (b.id == 1 || b.id == 2) { mc.displayGuiScreen(new GuiYesNo(this, t("sure"), t("sureText", b.id == 1 ? name(view.current()) : t("all")), b.id)); return; }
        else if (b.id == 3) view.counterDebug(!view.counterDebug());
        else { mc.displayGuiScreen(null); return; }
        initGui();
    }

    @Override public void confirmClicked(boolean yes, int id) {
        if (yes) {
            List<String> l = new ArrayList<String>(); for (KnifeDef k : view.knives()) l.add(k.id);
            view.kills().reset(id == 1 ? Collections.singletonList(view.current().id) : l);
        }
        mc.displayGuiScreen(this);
    }

    @Override public void drawScreen(int mx, int my, float pt) {
        drawDefaultBackground(); drawCenteredString(fontRendererObj, "Kill Counter", width / 2, top(), 0xFFFFFF); int y = top() + 20;
        for (KnifeDef k : view.knives()) {
            int c = k == view.current() ? 0x6CF5CF : 0xA0A0A0; drawString(fontRendererObj, name(k), width / 2 - 98, y, c);
            String n = String.format("%06d", view.kills().total(k.id)); drawString(fontRendererObj, n, width / 2 + 98 - fontRendererObj.getStringWidth(n), y, c); y += 11;
        }
        super.drawScreen(mx, my, pt);
    }

    @Override public boolean doesGuiPauseGame() { return false; }
}
