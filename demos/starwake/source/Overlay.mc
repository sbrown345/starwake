import Toybox.Graphics;
import Toybox.Lang;

enum MenuChoice { CLOSED = -1, PLAY, SAVE, LOAD, SOUND, EXIT }
const MENU_LEFT = 78;
const MENU_WIDTH = 310;
const MENU_TOP = 98;
const MENU_COUNT = 5;
const ROW_HEIGHT = 56;

class Overlay {
    private const NAMES = ["SLIPSTREAM", "MEDUSA", "QUICKSILVER", "SUN EATER"];
    private const HINTS = ["Tap a lane for stars", "Rescue to repair", "Find the gap", "Catch 3 stars"];
    private const GOLD = 0xffd54c;
    private const MINT = 0x6cffe6;
    private const WHITE = 0xffffff;
    private const NAVY = 0x0a1025;
    private var menuButton as Graphics.BufferedBitmap;
    private var logo as Graphics.BufferedBitmap;
    private var header as Graphics.BufferedBitmap;
    private var banner as Graphics.BufferedBitmap;
    private var card as Graphics.BufferedBitmap;
    private var shield as Graphics.BufferedBitmap;

    function initialize() {
        logo = texture(Rez.Drawables.Wordmark);
        header = blank(252, 68);
        banner = blank(348, 100);
        card = blank(420, 308);
        shield = blank(156, 42);
        menuButton = texture(Rez.Drawables.MenuKey);
        var dc = reset(shield);
        dc.setAntiAlias(true);
        Pit.slab(dc, 0, 0, 156, 42, MINT);
        label(dc, 78, 3, "SHIELD", NAVY);
    }

    private function blank(w as Number, h as Number) as Graphics.BufferedBitmap {
        return Graphics.createBufferedBitmap({:width => w, :height => h}).get() as Graphics.BufferedBitmap;
    }

    private function reset(buf as Graphics.BufferedBitmap) as Graphics.Dc {
        var dc = buf.getDc();
        dc.setColor(Graphics.COLOR_TRANSPARENT, Graphics.COLOR_TRANSPARENT);
        dc.clear();
        return dc;
    }

    private function label(dc as Graphics.Dc, x as Number, y as Number, text as String, color as Number) as Void {
        Pit.center(dc, x, y+19, text, color, Pit.body);
    }

    function cardText(g as Flight, best as Number) as Void {
        var dc = reset(card);
        dc.setAntiAlias(true);
        if (g.mode == TITLE) {
            Pit.slab(dc, 23, 0, 374, 80, Pit.INK);
            Pit.center(dc, 210, 22, "CLASSIC", Pit.WARM, Pit.body);
            Pit.center(dc, 210, 55, "Catch stars. Dodge X.", Pit.WHITE, Pit.detail);
            Pit.actionAt(dc, 210, 111, 252, "TAP TO FLY");
            return;
        }
        Pit.slab(dc, 13, 0, 394, 210, Pit.INK);
        var caption = g.mode == WON ? "HULL  +" + (g.hull * 500) : NAMES[g.sector];
        Pit.center(dc, 210, 31, caption, Pit.COOL, Pit.caption);
        Pit.center(dc, 210, 75, g.mode == WON ? "RIFT SEALED" : "RUN OVER", Pit.WHITE, Pit.title);
        Pit.center(dc, 210, 125, "SCORE   " + g.score, Pit.WARM, Pit.body);
        Pit.center(dc, 210, 166, "BEST   " + best, Pit.WHITE, Pit.detail);
        Pit.actionAt(dc, 210, 244, 252, "FLY AGAIN");
    }

    function launch(dc as Graphics.Dc) as Void {
        dc.setFill(0xa0050821);
        dc.fillRectangle(0, 0, 466, 466);
        dc.drawBitmap(160, 28, menuButton);
        dc.drawBitmap(Pit.TITLE_X, Pit.TITLE_Y, logo);
        dc.drawBitmap(23, 281, card);
    }

    function panel(dc as Graphics.Dc) as Void {
        dc.setFill(0x4a060b20);
        dc.fillRectangle(0, 0, 466, 466);
        dc.drawBitmap(23, 79, card);
        dc.drawBitmap(160, 28, menuButton);
    }

    function menu(dc as Graphics.Dc, g as Flight, choice as MenuChoice,
                  canSave as Boolean, slot as Checkpoint?, sound as String, notice as String) as Void {
        dc.setFill(0xd6070e1a);
        dc.fillRectangle(0, 0, 466, 466);
        dc.setAntiAlias(true);
        var paused = g.mode == PAUSED;
        Pit.heading(dc, 57, notice.length() > 0 ? notice : paused ? "PAUSED" : "CLASSIC");
        var items = [paused ? "Resume" : "New flight", "Save", "Load", "Sound", "Exit"];
        var icons = [Pit.PLAY, Pit.DISK, Pit.FOLDER, Pit.SPEAKER, Pit.EXIT];
        for (var i = PLAY; i <= EXIT; i++) {
            var disabled = (i == SAVE && !canSave) || (i == LOAD && slot == null);
            var detail = "";
            if (i == PLAY && paused) { detail = g.score.format("%05d"); }
            else if (i == SAVE && canSave) { detail = "S" + (g.sector+1); }
            else if (i == LOAD) {
                detail = slot == null ? "EMPTY" : "S" + (slot.flight.sector + 1) + "  " + slot.flight.score.format("%05d");
            } else if (i == SOUND) { detail = sound; }
            Pit.row(dc, MENU_LEFT, MENU_TOP + ROW_HEIGHT*i + 25, MENU_WIDTH, ROW_HEIGHT-6,
                icons[i], items[i], detail, choice == i, disabled);
        }
        Pit.back(dc, 413, paused ? "TITLE" : "CLOSE");
    }

    function section(g as Flight) as Void {
        var dc = reset(banner);
        dc.setFill(0xeb070b22);
        dc.fillPolygon([[19,0],[348,0],[329,100],[0,100]]);
        label(dc, 174, 10, (g.sector + 1) + " / 4   " + NAMES[g.sector], MINT);
        label(dc, 174, 52, HINTS[g.sector], WHITE);
        score(g);
    }

    function score(g as Flight) as Void {
        var dc = reset(header);
        dc.setFill(0xef050b20);
        dc.fillPolygon([[0,0],[252,0],[235,68],[17,68]]);
        for (var i = 0; i < 3; i++) {
            dc.setColor(i < g.hull ? 0xff4866 : 0x42263a, Graphics.COLOR_TRANSPARENT);
            dc.fillRoundedRectangle(18 + 18 * i, 24, 13, 21, 4);
        }
        label(dc, 125, 16, g.score.format("%05d"), WHITE);
        if (g.sector == 3) {
            label(dc, 210, 16, g.hits + "/3", GOLD);
        } else {
            label(dc, 210, 16, "x" + g.multiplier(), GOLD);
        }
        var progress = g.row * 172 / g.rows.size();
        dc.setColor(0x343958, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(40, 56, 172, 4);
        dc.setColor(MINT, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(40, 56, progress, 4);
    }

    function draw(dc as Graphics.Dc, g as Flight) as Void {
        dc.drawBitmap(107, 36, header);
        var age = g.clock - g.entered;
        if (age < 1450) {
            dc.drawBitmap(59, 164, banner);
        }
        if (g.charge == g.MAX_CHARGE) {
            dc.drawBitmap(155, 388, shield);
        } else {
            dc.setFill(0xe0050b20);
            dc.fillPolygon([[166,388],[311,388],[300,430],[155,430]]);
            for (var i = 0; i < g.MAX_CHARGE; i++) {
                dc.setColor(i < g.charge ? MINT : 0x384367, Graphics.COLOR_TRANSPARENT);
                dc.fillRoundedRectangle(173 + 42 * i, 404, 36, 10, 5);
            }
        }
    }
}
