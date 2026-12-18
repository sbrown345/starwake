import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.System;
import Toybox.WatchUi;

class StarwakeView extends WatchUi.View {
    var game as Flight = new Flight();
    var best as Number = 0;
    var choice as MenuChoice = CLOSED;
    var sound as GameSound = new GameSound();
    private var slot as Checkpoint?;
    private var notice as String = "";
    private var tunnel as Slipstream;
    private var scene as Scene;
    private var star as Graphics.BufferedBitmap;
    private var thorn as Graphics.BufferedBitmap;
    private var bell as Graphics.BufferedBitmap;
    private var flash as Graphics.BufferedBitmap;
    private var hud as Overlay;
    private var last as Number = 0;
    private var menuClock as Number = 0;
    private var shipX as Float = 233.0;
    private var bank as Float = 0.0;
    private var contactX as Number = 233;

    function initialize() {
        View.initialize();
        tunnel = new Slipstream();
        scene = tunnel;
        star = texture(Rez.Drawables.Nova);
        thorn = texture(Rez.Drawables.Thorn);
        bell = texture(Rez.Drawables.Bell);
        flash = texture(Rez.Drawables.Flare);
        hud = new Overlay();
        var saved = Application.Storage.getValue("best");
        if (saved instanceof Number) { best = saved; }
        hud.cardText(game, best);
    }

    function onShow() as Void {
        last = System.getTimer();
        WatchUi.requestUpdate();
    }

    function onHide() as Void {
        if (game.mode == FLYING) { openMenu(); }
        else { sound.quiet(); }
    }

    function openMenu() as Void {
        if (choice != CLOSED) { return; }
        sound.quiet();
        if (game.mode == FLYING) { game.mode = PAUSED; }
        slot = readCheckpoint();
        choice = PLAY;
        notice = "";
        WatchUi.requestUpdate();
    }

    private function canSave() as Boolean {
        return game.mode == PAUSED && game.hull > 0 && game.hits < 3 &&
            (game.sector != 3 || game.row < game.rows.size());
    }

    private function available(item as MenuChoice) as Boolean {
        if (item == SAVE) { return canSave(); }
        if (item == LOAD) { return slot != null; }
        return true;
    }

    private function setScene() as Void {
        if (game.sector == 0) { scene = tunnel; }
        else if (game.sector == 1) { scene = new Medusa(); }
        else if (game.sector == 2) { scene = new Mercury(); }
        else { scene = new Horizon(); }
        hud.section(game);
        last = System.getTimer();
    }

    private function load(saved as Checkpoint) as Void {
        game = saved.flight;
        setScene();
        contactX = saved.contactX;
        if (saved.strikes > 0) {
            scene.strikes = saved.strikes - 1;
            scene.trigger(saved.targetX, 330, saved.fired);
        }
        shipX = 113.0 + 120 * game.lane;
        bank = 0.0;
        choice = PLAY;
        notice = "LOADED";
    }

    function action() as Void {
        if (choice == EXIT) {
            System.exit();
        } else if (choice == SOUND) {
            sound.cycle();
            notice = "";
        } else if (choice == SAVE) {
            var saved = writeCheckpoint(game, contactX, scene);
            if (saved != null) {
                slot = saved;
                notice = "SAVED";
                choice = PLAY;
            } else {
                notice = "SAVE FAILED";
            }
        } else if (choice == LOAD) {
            load(slot as Checkpoint);
        } else if (game.mode == FLYING) {
            game.pulse();
        } else {
            if (game.mode != PAUSED) {
                game = new Flight();
                shipX = 233.0;
                bank = 0.0;
                setScene();
            }
            choice = CLOSED;
            slot = null;
            game.mode = FLYING;
            last = System.getTimer();
        }
        WatchUi.requestUpdate();
    }

    function back() as Boolean {
        if (game.mode == FLYING) {
            openMenu();
        } else if (choice != CLOSED && game.mode != PAUSED) {
            choice = CLOSED;
            slot = null;
        } else if (game.mode == TITLE) {
            var home = new PursuitView(false);
            WatchUi.switchToView(home, new PursuitControls(home), WatchUi.SLIDE_IMMEDIATE);
            return true;
        } else {
            choice = CLOSED;
            slot = null;
            game.mode = TITLE;
            hud.cardText(game, best);
        }
        last = System.getTimer();
        WatchUi.requestUpdate();
        return true;
    }

    function move(step as Number) as Void {
        if (choice != CLOSED) {
            do {
                choice = ((choice + step + MENU_COUNT) % MENU_COUNT) as MenuChoice;
            } while (!available(choice));
            notice = "";
            WatchUi.requestUpdate();
        } else if (game.mode == FLYING) {
            game.steer(game.lane + step);
        } else {
            openMenu();
        }
    }

    function tap(x as Number, y as Number) as Void {
        if (choice != CLOSED) {
            if (y >= 383) { back(); return; }
            if (x < MENU_LEFT || x >= MENU_LEFT + MENU_WIDTH ||
                y < MENU_TOP || y >= MENU_TOP + ROW_HEIGHT * MENU_COUNT) { return; }
            var item = ((y - MENU_TOP) / ROW_HEIGHT) as MenuChoice;
            if (!available(item)) { return; }
            choice = item;
            action();
        } else if (game.mode == FLYING && y < 106 && x >= 107 && x <= 359) {
            openMenu();
        } else if (game.mode != FLYING && y < 80) {
            openMenu();
        } else if (game.mode != FLYING || y >= 383) {
            action();
        } else {
            game.steer(x < 173 ? 0 : (x < 294 ? 1 : 2));
        }
    }

    private function update(dt as Number) as Void {
        var g = game;
        var sector = g.sector;
        var row = g.row;
        var remaining = dt;
        do {
            var slice = remaining > MAX_STEP_MS ? MAX_STEP_MS : remaining;
            g.advance(slice);
            remaining -= slice;
        } while (remaining > 0 && g.mode == FLYING);
        if (g.mode != FLYING) {
            sound.quiet();
            if (g.score > best) {
                best = g.score;
                Application.Storage.setValue("best", best);
            }
            hud.cardText(g, best);
            return;
        }
        sound.flight(g.clock);
        if (g.sector != sector) {
            setScene();
        } else if (g.row != row) {
            contactX = 113 + 120 * g.lane;
            if (g.sector != 0 && (g.result == STAR || g.result == RESCUE)) {
                scene.trigger(contactX, 330, g.clock);
            }
            hud.score(g);
            sound.contact(g.result);
            if (DIAGNOSTICS) {
                System.println([g.sector, g.row, g.lane, g.result, g.hull, g.score]);
            }
        }
        var distance = 113 + g.lane * 120 - shipX;
        bank = distance * 0.0035;
        shipX += distance * (dt < 65 ? dt / 65.0 : 1.0);
    }

    private function wave(dc as Graphics.Dc, index as Number, due as Number) as Void {
        var g = game;
        var progress = 1.0 - due / (g.INTERVAL[g.sector] * 1.38);
        if (progress < 0) { return; }
        var y = 116 + (214 * progress).toNumber();
        var r = 16 + (20 * progress).toNumber();
        var spacing = 82 + (38 * progress).toNumber();
        var drift = 0;
        if (g.sector == 1) {
            drift = (Math.sin(progress * 6.28318) * 32).toNumber();
        } else if (g.sector == 2) {
            spacing -= (54 * Math.sin(progress * 3.14159)).toNumber();
        } else if (g.sector == 3) {
            y = 116 + (214 * progress * progress).toNumber();
        }
        var cells = g.rows[index];
        for (var i = 0; i < 3; i++) {
            var kind = cells[i];
            var x = 233 + (i - 1) * spacing + drift;
            if (kind == RESCUE) {
                dc.setFill(0xf3073546);
                dc.fillCircle(x, y, r);
                dc.setColor(0x69ffcc, Graphics.COLOR_TRANSPARENT);
                dc.setPenWidth(3);
                dc.drawCircle(x, y, r);
                dc.drawScaledBitmap(x - r, y - r, 2 * r, r * 3 / 2, bell);
                dc.fillRectangle(x - 7, y + 6, 14, 4);
                dc.fillRectangle(x - 2, y + 1, 4, 14);
            } else if (kind != CLEAR) {
                dc.drawScaledBitmap(x - r, y - r, 2 * r, 2 * r, kind == STAR ? star : thorn);
            }
        }
    }

    private function flight(dc as Graphics.Dc, dt as Number) as Void {
        var g = game;
        var age = g.clock - g.contact;
        var boost = age < 670 && g.result == STAR ? 1.0 - age / 670.0 : 0.0;
        if (g.sector == 0) {
            tunnel.advance(dt, boost * 0.52);
            tunnel.tunnel(dc, g.clock * 0.001, (shipX - 233) / 160.0, 0.0, boost);
        } else {
            scene.draw(dc, g.clock);
        }
        dc.setFill(g.result == THORN && age < 210 ? 0xaff40037 : 0x6604071c);
        dc.fillRectangle(0, 0, 466, 466);
        for (var i = 0; i < 3; i++) {
            var x = 113 + i * 120;
            dc.setFill(i == g.lane ? 0xd0091728 : 0x92030717);
            dc.fillEllipse(x, 335, 47, 17);
            dc.setColor(i == g.lane ? 0x44ffeb : 0xb0bbd2, Graphics.COLOR_TRANSPARENT);
            dc.fillRectangle(x - 21, 351, 42, 3);
        }
        var total = g.rows.size();
        if (g.row < total && g.hull > 0 && g.hits < 3) {
            var due = g.remaining();
            if (g.row + 1 < total) { wave(dc, g.row + 1, due + g.INTERVAL[g.sector]); }
            wave(dc, g.row, due);
        }
        if (g.shieldUntil > g.clock) {
            dc.setFill(0x563affef);
            dc.fillCircle(shipX.toNumber(), 330, 54);
            dc.setColor(0x79fff8, Graphics.COLOR_TRANSPARENT);
            dc.setPenWidth(4);
            dc.drawCircle(shipX.toNumber(), 330, 54);
        }
        var shake = age < 320 && g.result == THORN ? 9 * Math.sin(age * 0.08).toFloat() : 0.0;
        tunnel.skimmer(dc, shipX + shake, 330.0, bank, boost, 0.70);
        if (age < 460 && g.result != CLEAR) {
            var fx = contactX;
            var size = (460 - age) / 7 + 1;
            dc.drawScaledBitmap(fx - size, 324 - size, 2 * size, 2 * size, flash);
        }
        if (g.mode != FLYING) { return; }
        hud.draw(dc, g);
        var arrival = g.clock - g.entered;
        if (g.sector > 0 && arrival < 320) {
            dc.setFill((((320 - arrival) * 255 / 320) << 24) | 0x08112b);
            dc.fillRectangle(0, 0, 466, 466);
        } else if (g.sector < 3 && g.row == total && g.hull > 0 && age > 480) {
            dc.setFill((((age - 480) * 255 / 420) << 24) | 0x08112b);
            dc.fillRectangle(0, 0, 466, 466);
        }
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        var now = System.getTimer();
        var dt = now - last;
        last = now;
        if (dt < 0) { dt = 0; }
        else if (dt > MAX_FRAME_MS) { dt = MAX_FRAME_MS; }
        if (game.mode == FLYING) { update(dt); }
        if (game.mode == TITLE) {
            if (choice != CLOSED) { dt = 0; }
            menuClock += dt;
            var t = menuClock * 0.001;
            tunnel.advance(dt, 0.0);
            tunnel.tunnel(dc, t, 0.0, 0.0, 0.0);
            if (choice == CLOSED) { hud.launch(dc); }
            tunnel.skimmer(dc, 233.0, 223.0 + Math.sin(t * 3).toFloat() * 4, 0.22 * Math.sin(t * 2).toFloat(), 0.25, 0.94);
        } else {
            flight(dc, game.mode == FLYING ? dt : 0);
        }
        if (choice != CLOSED) {
            hud.menu(dc, game, choice, canSave(), slot, sound.label(), notice);
            return;
        }
        if (game.mode != FLYING && game.mode != TITLE) { hud.panel(dc); }
        if (game.mode == TITLE || game.mode == FLYING) { WatchUi.requestUpdate(); }
    }
}
