import Toybox.Graphics;
import Toybox.Lang;

module Pit {
    enum Icon {
        FLAG, DISK, FOLDER, SPEAKER, SLIDERS, GAMEPAD, ROAD, PENCIL, CAMERA,
        BOOK, EXIT, PLAY, COMPASS, GHOST, INFINITY, CUP, SHIELD,
        TARGET, BOLT, WATCH, CHART, TRACK, VIBRATION, LIGHT, NOTE
    }

    const TITLE_X = 40;
    const TITLE_Y = 98;
    const INK = 0x070e1a;
    const PLATE = 0x18283d;
    const EDGE = 0x37516b;
    const WHITE = 0xf3f8ff;
    const DIM = 0xa4bcd5;
    const COOL = 0x81dbff;
    const HOT = 0xff693a;
    const WARM = 0xff9861;

    var title as Graphics.FontType = Graphics.FONT_XTINY;
    var body as Graphics.FontType = Graphics.FONT_XTINY;
    var detail as Graphics.FontType = Graphics.FONT_XTINY;
    var caption as Graphics.FontType = Graphics.FONT_XTINY;
    var marks as Graphics.BufferedBitmap?;
    var labels as Dictionary<String, Graphics.BufferedBitmap> = {};
    var tags as Dictionary<String, Graphics.BufferedBitmap> = {};
    var tint as {:tintColor as Number} = {:tintColor => WHITE};

    function face(size as Number, name as String) as Graphics.FontType {
        var font = Graphics.getVectorFont({:face => [name, "RobotoRegular"], :size => size});
        return font == null ? Graphics.FONT_XTINY : font;
    }

    function setup() as Void {
        if (marks != null) { return; }
        title = face(35, "RobotoCondensedBold");
        body = face(29, "RobotoCondensedBold");
        detail = face(25, "RobotoCondensedRegular");
        caption = face(22, "RobotoCondensedBold");
        marks = tile(Rez.Drawables.Marks);
    }

    function preload(names as Array<String>, font as Graphics.FontType, cache as Dictionary<String, Graphics.BufferedBitmap>) as Void {
        var dc = (marks as Graphics.BufferedBitmap).getDc();
        for (var i = 0; i < names.size(); i++) {
            var name = names[i];
            var w = dc.getTextWidthInPixels(name, font) + 4;
            var img = Graphics.createBufferedBitmap({:width => w, :height => 36, :colorDepth => 16}).get() as Graphics.BufferedBitmap;
            var line = img.getDc();
            line.setColor(Graphics.COLOR_TRANSPARENT, Graphics.COLOR_TRANSPARENT);
            line.clear();
            line.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
            line.drawText(2, 18, font, name, Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
            cache[name] = img;
        }
    }

    function openGarage() as Void {
        if (!labels.isEmpty()) { return; }
        preload(["3 laps", "Save", "Load", "Sound", "Classic", "19.2 km", "Exit", "Resume", "Camera", "Controls", "EVENTS + TUNE"], body, labels);
        preload(["LAP 1", "LAP 2", "LAP 3", "RUN", "EMPTY", "OFF", "MUSIC", "FX", "NOSE", "CHASE"], caption, tags);
    }

    function closeGarage() as Void {
        labels = {};
        tags = {};
    }

    function nameplate(dc as Graphics.Dc, x as Number, y as Number, name as String, ink as Number) as Void {
        var img = labels.get(name);
        if (img == null) {
            dc.setColor(ink, Graphics.COLOR_TRANSPARENT);
            dc.drawText(x, y, body, name, Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
        } else {
            tint[:tintColor] = ink;
            dc.drawBitmap2(x-2, y-18, img, tint);
        }
    }

    function center(dc as Graphics.Dc, x as Number, y as Number, value as String, ink as Number, font as Graphics.FontType) as Void {
        dc.setColor(ink, Graphics.COLOR_TRANSPARENT);
        dc.drawText(x, y, font, value, Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    function slab(dc as Graphics.Dc, x as Number, y as Number, w as Number, h as Number, ink as Number) as Void {
        var r = x+w;
        var b = y+h;
        var s = h/4;
        dc.setColor(ink, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon([[x+s,y],[r,y],[r-s,b],[x,b]]);
    }

    function mark(dc as Graphics.Dc, x as Number, y as Number, i as Icon, ink as Number) as Void {
        var left = i * 32;
        dc.drawBitmap2(x-16-left, y-16, marks as Graphics.BufferedBitmap, {
            :bitmapX => left, :bitmapY => 0, :bitmapWidth => 32, :bitmapHeight => 32, :tintColor => ink
        });
    }

    function arrow(dc as Graphics.Dc, x as Number, y as Number, d as Number, ink as Number) as Void {
        dc.setColor(ink, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon([[x-7*d,y-11],[x,y-11],[x+9*d,y],[x,y+11],[x-7*d,y+11],[x+2*d,y]]);
    }

    function heading(dc as Graphics.Dc, y as Number, value as String) as Void {
        var font = dc.getTextWidthInPixels(value, title) > 278 ? body : title;
        center(dc, 233, y, value, WHITE, font);
        slab(dc, 207, y+22, 39, 4, HOT);
        slab(dc, 249, y+22, 10, 4, HOT);
    }

    function stepper(dc as Graphics.Dc, y as Number, spread as Number, value as String, ink as Number) as Void {
        var font = dc.getTextWidthInPixels(value, title) <= spread*2-64 ? title : body;
        center(dc, 233, y, value, ink, font);
        for (var d = -1; d <= 1; d += 2) {
            var x = 233 + d * spread;
            slab(dc, x-25, y-21, 50, 42, PLATE);
            arrow(dc, x, y, d, WARM);
        }
    }

    function panel(dc as Graphics.Dc, x as Number, y as Number, w as Number, h as Number, active as Boolean) as Void {
        slab(dc, x, y-h/2, w, h, active ? WHITE : PLATE);
        if (active) {
            slab(dc, x, y-h/2, h/4+8, h, HOT);
            slab(dc, x+11, y-h/2, h/4+3, h, HOT);
        } else {
            dc.setColor(EDGE, Graphics.COLOR_TRANSPARENT);
            dc.fillRectangle(x+h/4, y-h/2, w-h/4, 1);
        }
    }

    function row(dc as Graphics.Dc, x as Number, y as Number, w as Number, h as Number, icon as Icon, label as String,
                 value as String, active as Boolean, disabled as Boolean) as Void {
        panel(dc, x, y, w, h, active);
        var ink = active ? INK : disabled ? 0x8097af : WHITE;
        var accent = active ? 0x244366 : disabled ? 0x768ea7 : COOL;
        mark(dc, x+39, y, icon, active ? INK : accent);
        nameplate(dc, x+64, y, label, ink);
        if (value.length() > 0) {
            var tag = tags.get(value);
            if (tag == null) {
                dc.setColor(accent, Graphics.COLOR_TRANSPARENT);
                dc.drawText(x+w-19, y, caption, value, Graphics.TEXT_JUSTIFY_RIGHT | Graphics.TEXT_JUSTIFY_VCENTER);
            } else {
                tint[:tintColor] = accent;
                dc.drawBitmap2(x+w-17-tag.getWidth(), y-18, tag, tint);
            }
        }
    }

    function action(dc as Graphics.Dc, y as Number, w as Number, label as String) as Void {
        actionAt(dc, 233, y, w, label);
    }

    function actionAt(dc as Graphics.Dc, cx as Number, y as Number, w as Number, label as String) as Void {
        var x = cx-w/2;
        slab(dc, x, y-24, w, 48, HOT);
        slab(dc, x-10, y-24, 18, 48, HOT);
        slab(dc, x+w-8, y-24, 18, 48, HOT);
        dc.setColor(0xffb085, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(x+13, y-24, w-14, 2);
        center(dc, cx-12, y, label, INK, body);
        arrow(dc, x+w-36, y, 1, INK);
        arrow(dc, x+w-26, y, 1, INK);
    }

    function back(dc as Graphics.Dc, y as Number, value as String) as Void {
        var w = dc.getTextWidthInPixels(value, caption);
        arrow(dc, 219-w/2, y, -1, WARM);
        center(dc, 245, y, value, WHITE, caption);
    }
}
