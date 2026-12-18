import Toybox.Application;
import Toybox.Lang;

const SAVE_KEY = "flight-v1";

class Checkpoint {
    var flight as Flight;
    var contactX as Number;
    var strikes as Number;
    var targetX as Number;
    var fired as Number;

    function initialize(data as Array<Number>) {
        flight = new Flight();
        var g = flight;
        g.mode = PAUSED;
        g.sector = data[0];
        g.row = data[1];
        g.lane = data[2];
        g.hull = data[3];
        g.score = data[4];
        g.streak = data[5];
        g.hits = data[6];
        g.charge = data[7];
        g.clock = data[8];
        g.entered = data[9];
        g.shieldUntil = data[10];
        g.contact = data[11];
        g.result = data[12] as Encounter;
        contactX = data[13];
        strikes = data[14];
        targetX = data[15];
        fired = data[16];
    }

    function valid() as Boolean {
        var g = flight;
        return g.sector >= 0 && g.sector < g.ROUTE.size() &&
            g.row >= 0 && g.row <= g.ROUTE[g.sector].size() &&
            g.lane >= 0 && g.lane <= 2 && g.hull > 0 && g.hull <= 3 &&
            g.score >= 0 && g.streak >= 0 && g.hits >= 0 && g.hits < 3 &&
            g.charge >= 0 && g.charge <= g.MAX_CHARGE &&
            g.entered >= 0 && g.clock >= g.entered && g.contact <= g.clock &&
            g.shieldUntil >= 0 && g.shieldUntil <= g.clock + g.SHIELD_MS &&
            g.result >= CLEAR && g.result <= BLOCKED && strikes >= 0 && strikes <= g.row;
    }
}

function readCheckpoint() as Checkpoint? {
    var data;
    try {
        data = Application.Storage.getValue(SAVE_KEY);
    } catch (e) {
        return null;
    }
    if (!(data instanceof Array) || data.size() != 17) { return null; }
    for (var i = 0; i < data.size(); i++) {
        if (!(data[i] instanceof Number)) { return null; }
    }
    var saved = new Checkpoint(data as Array<Number>);
    if (!saved.valid()) { return null; }
    saved.flight.loadSector();
    return saved;
}

function writeCheckpoint(g as Flight, x as Number, scene as Scene) as Checkpoint? {
    try {
        Application.Storage.setValue(SAVE_KEY, [
            g.sector, g.row, g.lane, g.hull, g.score, g.streak, g.hits, g.charge,
            g.clock, g.entered, g.shieldUntil, g.contact, g.result,
            x, scene.strikes, scene.targetX, scene.fired
        ]);
        return readCheckpoint();
    } catch (e) {
        return null;
    }
}
