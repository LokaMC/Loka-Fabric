package com.lokamc.ui.mixin;

import com.lokamc.ui.presence.LokaPresenceSession;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.Hud;
import net.minecraft.network.chat.numbers.StyledFormat;
import net.minecraft.resources.Identifier;
import net.minecraft.world.scores.Objective;
import net.minecraft.world.scores.PlayerScoreEntry;
import net.minecraft.world.scores.PlayerTeam;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import java.util.Comparator;

@Mixin(Hud.class)
abstract class SidebarMixin {
    @Shadow @Final private static Comparator<PlayerScoreEntry> SCORE_DISPLAY_ORDER;
    @Unique private static final Identifier SLATE = Identifier.parse("loka_ui:textures/gui/menu_slate.png");
    @Unique private static final Identifier LOGO = Identifier.parse("loka_ui:textures/gui/loka_logo.png");

    // Normal alpha compositing gives 1 - (76/255 * 128/255) = 85.0% opacity.
    @Unique private static final int SLATE_COLOR = 0xb3ffffff;
    @Unique private static final int SLATE_TINT = 0x7f06050e;

    @Inject(method = "displayScoreboardSidebar", at = @At("HEAD"), cancellable = true)
    private void lokaSidebar(GuiGraphicsExtractor g, Objective objective, CallbackInfo ci) {
        var mc = Minecraft.getInstance();
        var server = mc.getCurrentServer();
        if (server == null || !LokaPresenceSession.isLoka(server.ip)) return;

        var board = objective.getScoreboard();
        var title = objective.getDisplayName();
        var font = mc.font;
        var format = objective.numberFormatOrDefault(StyledFormat.SIDEBAR_DEFAULT);
        var rows = board.listPlayerScores(objective).stream().filter(e -> !e.isHidden())
            .sorted(SCORE_DISPLAY_ORDER).limit(15).toList();
        if (rows.isEmpty()) return;
        if (mc.getResourceManager().getResource(SLATE).isEmpty()
                || mc.getResourceManager().getResource(LOGO).isEmpty()) return;

        var labels = new net.minecraft.network.chat.Component[rows.size()];
        var scores = new net.minecraft.network.chat.Component[rows.size()];
        int width = Math.max(110, font.width(title) + 18);
        for (int i = 0; i < rows.size(); i++) {
            var row = rows.get(i);
            labels[i] = PlayerTeam.formatNameForTeam(board.getPlayersTeam(row.owner()), row.ownerName());
            scores[i] = row.formatValue(format);
            int valueWidth = font.width(scores[i]);
            width = Math.max(width, 16 + font.width(labels[i]) + (valueWidth == 0 ? 0 : valueWidth + 9));
        }
        int height = 40 + rows.size()*12;
        float scale = Math.min(.75f, Math.min(g.guiWidth()*.38f/width, (g.guiHeight()-50f)/height));
        var pose = g.pose();
        pose.pushMatrix();
        try {
            pose.translate(Math.round(g.guiWidth()-width*scale)-8, Math.round((g.guiHeight()-height*scale)/2)+4);
            pose.scale(scale,scale);
            // Tint the texture itself. An opaque shadow or backing fill would defeat the alpha.
            g.blit(RenderPipelines.GUI_TEXTURED, SLATE, 0,0,0f,0f,width,height,width,height,SLATE_COLOR);
            g.fill(0,0,width,height,SLATE_TINT);
            g.fill(0,0,width,1,0xffe9a43c);
            g.fill(0,height-1,width,height,0xffb97b3d);
            g.fill(6,33,width-6,34,0x99c29156);
            g.blit(LOGO, width/2-21,4,width/2+21,18,0,1,0,1);
            g.centeredText(font,title,width/2,22,0xffffd477);
            for (int i = 0; i < rows.size(); i++) {
                int y = 38 + i*12;
                if (i%2==1) g.fill(2,y-2,width-2,y+9,0x0affffff);
                g.text(font,labels[i],8,y,0xfff7f5ed,true);
                g.text(font,scores[i],width-8-font.width(scores[i]),y,0xffffd477,true);
            }
        } finally {
            pose.popMatrix();
        }
        ci.cancel();
    }
}
