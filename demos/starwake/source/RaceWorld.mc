import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

typedef GridTransform as [Float, Float, Float, Float, Float, Float];

// Seen from the low side of a roll, a full twist would turn the far road's back to the camera.
const TWIST_EASE = 0.35;

class RaceWorld {
    private const NIGHT = 0x080823;
    private const ORBIT_SIZE = 192;
    private const SKYLINE_HEIGHT = 280;
    private const GROUND_TOP = 180;
    private const GROUND_HEIGHT = 386;
    private const GROUND_SCALE = 1.0 * GROUND_HEIGHT / ORBIT_SIZE;
    private const HIDDEN_ROWS = (SKYLINE_HEIGHT - GROUND_TOP) * ORBIT_SIZE / GROUND_HEIGHT;
    private const ORBIT_SCALE = 272.0 / ORBIT_SIZE;
    private const PILOT_RISE = 5.0 * 466 / 68 + 35 * 0.68;
    private const PILOT_HORIZON = 214;
    private const WALL_RADIUS = 48.0 * 466 / 68;
    private const TILE_RADIUS = 47.0 * 466 / 68;
    private const RACER_RADIUS = 43.0 * 466 / 68;
    private const CHASE_ORBIT = RACER_RADIUS - 105;
    private const WALL_LIFT = WALL_RADIUS - RACER_RADIUS - 14;
    private const SLEEVE_SCALE = WALL_RADIUS / 28.875;
    var film as FinishShot;
    var models as MachineViews = new MachineViews();
    private var mounts as Array<Array<Float>>;
    private var gridEyes as Array<Array<Float>> = gridLenses();
    private var circuit as Array<Float> = circuitBends();
    private var bonnet as NoseCam;
    private var advance as Float = 0.0;
    private var pacer as Graphics.BufferedBitmap;
    private var bankLeft as Graphics.BufferedBitmap = tile(Rez.Drawables.BankLeft);
    private var bankRight as Graphics.BufferedBitmap = tile(Rez.Drawables.BankRight);
    private var city as Graphics.BufferedBitmap;
    private var blocks as Array<Graphics.BufferedBitmap>;
    private var stall as Graphics.BufferedBitmap = tile(Rez.Drawables.Stall);
    private var towers as Array<Graphics.BufferedBitmap>;
    private var district as Array<Number> = [];
    private var gridFaces as Array<Array<Float>> = [];
    private var gridPaint as Array<Graphics.BufferedBitmap> = [];
    private var towerSides as Array<Graphics.BufferedBitmap>;
    private var roofs as Array<Graphics.BufferedBitmap>;
    private var rush as Graphics.BufferedBitmap;
    private var bankTile as Graphics.BufferedBitmap;
    private var bankFoot as Graphics.BufferedBitmap;
    private var bankLip as Graphics.BufferedBitmap;
    private var bankStart as Float = 0.0;
    private var bankEnd as Float = 0.0;
    private var bankRamp as Float = 0.0;
    private var pipeFloor as Graphics.BufferedBitmap;
    private var bankRise as Float = 0.0;
    private var wallX as Float = 0.0;
    private var wallY as Float = 0.0;
    private var deck as Graphics.BufferedBitmap;
    private var bright as Graphics.BufferedBitmap;
    private var gridRoad as Graphics.BufferedBitmap;
    private var pair as Graphics.BufferedBitmap;
    private var brightPair as Graphics.BufferedBitmap;
    private var checker as Graphics.BufferedBitmap;
    private var gridTiles as Array<Graphics.BufferedBitmap>;
    private var accel as Array<Graphics.BufferedBitmap>;
    private var pit as Array<Graphics.BufferedBitmap>;
    private var car as Array<Graphics.BufferedBitmap>;
    private var spin as Array<Graphics.BufferedBitmap> = [];
    private var low as Array<Array<Graphics.BufferedBitmap>> = [];
    private var rivals as Array<Array<Graphics.BufferedBitmap>>;
    private var healthBars as Array<Graphics.BufferedBitmap> = [];
    private var lastHealth as Array<Number> = [-1, -1, -1, -1, -1];
    private var shadow as Graphics.BufferedBitmap;
    private var exhaust as Graphics.BufferedBitmap;
    private var wake as Graphics.BufferedBitmap;
    private var sparks as Graphics.BufferedBitmap;
    private var farPortal as Graphics.BufferedBitmap;
    private var portal as Graphics.BufferedBitmap;
    private var mouthX as Float = 0.0;
    private var mouthY as Float = 0.0;
    private var mouthRadius as Float = 0.0;
    private var tubeBlend as Float = 0.0;
    private var tubeRise as Float = 0.0;
    private var tubeRate as Float = 0.0;
    private var tubeBend as Float = 0.0;
    private var tubeStart as Float = 0.0;
    private var tubeLeft as Float = 0.0;
    private var tubeWall as Graphics.BufferedBitmap;
    private var sleeve as Graphics.BufferedBitmap;
    private var bowlIn as Graphics.BufferedBitmap;
    private var bowlOut as Graphics.BufferedBitmap;
    private var rib as Graphics.BufferedBitmap;
    private var cap as Graphics.BufferedBitmap;
    private var farRib as Graphics.BufferedBitmap;
    private var ramps as Array<Graphics.BufferedBitmap>;
    private var landings as Array<Graphics.BufferedBitmap>;
    private var precision as Array<Graphics.BufferedBitmap>;
    private var gate as Graphics.BufferedBitmap;
    private var repairGate as Graphics.BufferedBitmap = tile(Rez.Drawables.RepairGate);
    private var cameraLift as Float = 0.0;
    private var tunnelPair as Graphics.BufferedBitmap;
    private var tunnelDeck as Graphics.BufferedBitmap;
    private var lit as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode, :tintColor as Number};
    private var sun as Horizon = new Horizon();
    private var xf as Graphics.AffineTransform = new Graphics.AffineTransform();
    private var opts as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode};
    private var gridGround as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode, :bitmapY as Number, :bitmapHeight as Number};
    private var visibleGround as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode, :bitmapY as Number, :bitmapHeight as Number};
    private var scenery as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode};
    private var lighting as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode, :tintColor as Number};
    private var roadRise as Float = 219.0;
    private var bankScale as Float = 1.0;
    private var horizon as Float = 135.0;
    private var roll as Float = 0.0;
    private var depthFloor as Float = 1.0;
    private var curve as Float = 0.0;
    private var camera as Float = 0.0;
    private const STRIPS = 12;
    private const BLOCK_METRES = 192;
    private var farTri as Array<Graphics.BufferedBitmap>;
    private var nearTri as Array<Graphics.BufferedBitmap>;
    private var zenith as Graphics.BufferedBitmap;
    private var nadir as Graphics.BufferedBitmap;
    private var px as Float = 0.0;
    private var py as Float = 0.0;
    private var dx as Float = 0.0;
    private var dy as Float = 0.0;
    private var scaleAt as Float = 1.0;
    private var twist as Float = 0.0;
    private var helixSlope as Float = 0.0;
    private var helixBow as Float = 0.0;
    private var frontRise as Float = 0.0;
    private var frontShift as Float = 0.0;
    private var stunt as Boolean = false;
    private var entry as Number = 28;
    private var exit as Number = 53;
    private var lamps as Array<Number> = new [STRIPS] as Array<Number>;
    private var section as Number = 0;
    private var depth as Float = 0.0;

    private function fleet(ids as Array<ResourceId>) as Array<Graphics.BufferedBitmap> {
        var set = [] as Array<Graphics.BufferedBitmap>;
        for (var i = 0; i < ids.size(); i++) { set.add(tile(ids[i])); }
        return set;
    }

    function releaseCamera() as Void {
        car = [car[0]];
        spin = [];
        low = [];
        film.release();
    }

    function setCamera(nose as Boolean) as Void {
        if (nose ? low.size() > 0 : spin.size() > 0) { return; }
        releaseCamera();
        if (nose) {
            var amber = fleet(models.amberLow);
            var green = fleet(models.jadeLow);
            low = [amber, green, fleet(models.violetLow), amber, green];
        } else {
            for (var i = 1; i < models.chaseViews.size(); i++) { car.add(tile(models.chaseViews[i])); }
            spin = fleet(models.spinViews);
        }
    }

    function initialize() {
        mounts = models.chaseMounts;
        car = [tile(models.chaseViews[0])];
        for (var i = 0; i < 5; i++) {
            healthBars.add(Graphics.createBufferedBitmap({:width => 64, :height => 9}).get() as Graphics.BufferedBitmap);
        }
        ramps = [tile(Rez.Drawables.JumpRamp), tile(Rez.Drawables.JumpRamp0), tile(Rez.Drawables.JumpRamp1), tile(Rez.Drawables.JumpRamp2)];
        landings = [tile(Rez.Drawables.JumpLand), tile(Rez.Drawables.JumpLand0),
            tile(Rez.Drawables.JumpLand1), tile(Rez.Drawables.JumpLand2)];
        precision = [tile(Rez.Drawables.Precision0), tile(Rez.Drawables.Precision1),
            tile(Rez.Drawables.Precision2), tile(Rez.Drawables.Precision3)];
        gate = tile(Rez.Drawables.AirGate);
        tunnelPair = tile(Rez.Drawables.TunnelPair);
        tunnelDeck = tile(Rez.Drawables.TunnelDeck);
        farPortal = tile(Rez.Drawables.FarPortal);
        portal = tile(Rez.Drawables.Portal);
        tubeWall = tile(Rez.Drawables.Cylinder);
        sleeve = tile(Rez.Drawables.Sleeve);
        bowlIn = tile(Rez.Drawables.BowlIn);
        bowlOut = tile(Rez.Drawables.BowlOut);
        rib = tile(Rez.Drawables.Bore);
        cap = tile(Rez.Drawables.EndBore);
        farRib = tile(Rez.Drawables.FarBore);
        lit = {:transform => xf, :filterMode => Graphics.FILTER_MODE_BILINEAR, :tintColor => 0xffffff};
        gridGround = {:transform => xf, :filterMode => Graphics.FILTER_MODE_BILINEAR, :bitmapY => 0, :bitmapHeight => ORBIT_SIZE};
        visibleGround = {:transform => xf, :filterMode => Graphics.FILTER_MODE_POINT, :bitmapY => HIDDEN_ROWS,
            :bitmapHeight => ORBIT_SIZE - HIDDEN_ROWS};
        scenery = {:transform => xf, :filterMode => Graphics.FILTER_MODE_POINT};
        lighting = {:transform => xf, :filterMode => Graphics.FILTER_MODE_POINT, :tintColor => 0xffffff};
        city = tile(Rez.Drawables.Metro);
        wake = surface(Rez.Drawables.Wake, 120, Graphics.ALPHA_BLENDING_FULL);
        blocks = fleet([Rez.Drawables.Crown0, Rez.Drawables.Crown1, Rez.Drawables.Facade0,
            Rez.Drawables.Facade1, Rez.Drawables.Gable0, Rez.Drawables.Gable1]);
        towers = [tile(Rez.Drawables.TowerA), tile(Rez.Drawables.TowerB),
            tile(Rez.Drawables.TowerC), tile(Rez.Drawables.TowerD)];
        towerSides = [tile(Rez.Drawables.TowerSide0), tile(Rez.Drawables.TowerSide1),
            tile(Rez.Drawables.TowerSide2), tile(Rez.Drawables.TowerSide3)];
        roofs = [tile(Rez.Drawables.Roof0), tile(Rez.Drawables.Roof1),
            tile(Rez.Drawables.Roof2), tile(Rez.Drawables.Roof3)];
        var seed = 151;
        for (var i = 0; i < 128; i++) {
            seed = (seed * 25173 + 13849) & 65535;
            if (i > 0 && (district[i-1] >> 14) == (seed >> 14)) { seed ^= 16384; }
            district.add(seed);
        }
        farTri = [tile(Rez.Drawables.FarTri0),
            tile(Rez.Drawables.FarTri1),
            tile(Rez.Drawables.FarTri2),
            tile(Rez.Drawables.FarTri3)];
        nearTri = [tile(Rez.Drawables.NearTri0),
            tile(Rez.Drawables.NearTri1),
            tile(Rez.Drawables.NearTri2),
            tile(Rez.Drawables.NearTri3)];
        zenith = surface(Rez.Drawables.Zenith, ORBIT_SIZE, Graphics.ALPHA_BLENDING_PARTIAL);
        nadir = surface(Rez.Drawables.Nadir, ORBIT_SIZE, Graphics.ALPHA_BLENDING_PARTIAL);
        rush = tile(Rez.Drawables.Rush);
        bankTile = tile(Rez.Drawables.Bank);
        bankFoot = tile(Rez.Drawables.BankFoot);
        bankLip = tile(Rez.Drawables.BankLip);
        pipeFloor = tile(Rez.Drawables.PipeFloor);
        deck = tile(Rez.Drawables.Deck);
        bright = tile(Rez.Drawables.LitDeck);
        accel = [tile(Rez.Drawables.Accelerator1), tile(Rez.Drawables.Accelerator2), tile(Rez.Drawables.Accelerator3),
            tile(Rez.Drawables.Accelerator4), tile(Rez.Drawables.Accelerator5), tile(Rez.Drawables.Accelerator6)];
        pit = [tile(Rez.Drawables.Pit1), tile(Rez.Drawables.Pit2), tile(Rez.Drawables.Pit3),
            tile(Rez.Drawables.Pit4), tile(Rez.Drawables.Pit5), tile(Rez.Drawables.Pit6),
            tile(Rez.Drawables.Pit7), tile(Rez.Drawables.Pit8)];
        gridRoad = tile(Rez.Drawables.GridRoad);
        pair = tile(Rez.Drawables.Pair);
        brightPair = tile(Rez.Drawables.LitPair);
        checker = tile(Rez.Drawables.GridLine);
        gridTiles = [pair, tile(Rez.Drawables.GridOver), tile(Rez.Drawables.GridTilt), checker, gridRoad];
        shadow = texture(Rez.Drawables.Hover);
        var amber = fleet(models.amberViews);
        var green = fleet(models.jadeViews);
        var pink = fleet(models.violetViews);
        rivals = [amber, green, pink, amber, green];
        exhaust = texture(Rez.Drawables.Turbine);
        sparks = texture(Rez.Drawables.Sparks);
        pacer = tile(Rez.Drawables.Pacer);
        bonnet = new NoseCam();
        film = new FinishShot(models, city, exhaust, shadow, sparks);
        opts = {:transform => xf, :filterMode => Graphics.FILTER_MODE_BILINEAR};
    }

    function showroom(dc as Graphics.Dc, tab as Number, portrait as Number) as Void {
        if (tab == 0) {
            xf.setMatrix([1.7, 0.0, -463.0, 0.0, 1.7, -5.0]);
            lit[:tintColor] = 0x383e57;
            dc.drawBitmap2(0, 0, city, lit);
        } else {
            xf.setMatrix([2.5, 0.0, -7.0, 0.0, 2.5, -7.0]);
            dc.drawBitmap2(0, 0, tab == 1 ? zenith : nadir, opts);
            dc.setFill(0xc9030c1b);
            dc.fillRectangle(0, 0, 466, 466);
        }
        if (portrait >= 0) {
            xf.setMatrix([2.10, -0.42, 58.3, 0.30, 2.10, 139.9]);
            dc.drawBitmap2(0, 0, rivals[portrait][6], opts);
        }
    }

    function fly(dc as Graphics.Dc, r as Race, ms as Number, title as Boolean) as Void {
        var length = title ? 4000 : FLYOVER_MS;
        var frame = ms >= length ? 100 : (ms * 100 + length/2) / length;
        var pose = title ? frame+101 : frame;
        var eye = gridEyes[pose];
        var u = eye[0];
        var lift = 1-u;
        var high = eye[1];
        var behind = eye[2];
        var co = eye[3];
        var si = eye[4];
        var sway = title && ms > length ? (Math.sin((ms-length)*0.0012) as Float) : 0.0;
        var shift = eye[5] + 68*sway;
        var swivel = -100*sway;
        var c = sway == 0 ? eye[6] : (Math.cos(sway*0.034) as Float);
        var s = sway == 0 ? eye[7] : (Math.sin(sway*0.034) as Float);
        var h = eye[8];
        var rise = eye[9];
        var lens = eye[10];
        var matrix = xf;
        var options = opts;
        var k = 2.35*lift + (title ? 3.13 : 604.0/272)*u;
        var down = title ? k : 2.35*lift + 386.0/272*u;
        var l = shift*0.25 + swivel - k*136;
        var topEdge = (title ? 0 : 115*u) - 48*lift - down*136;
        if (topEdge > -236 && topEdge > h-211) {
            topEdge = h < -25 ? -236.0 : h-211;
            if (down*272 < 235-topEdge) { down = (235-topEdge)/272; }
        }
        k *= ORBIT_SCALE;
        down *= ORBIT_SCALE;
        matrix.setMatrix([c*k, -s*down, 233+c*l-s*topEdge, s*k, c*down, 233+s*l+c*topEdge]);
        var top = h-158;
        var pan = -302 + shift*0.24 + swivel;
        if (top > -SKYLINE_HEIGHT && top < 0 && pan >= 235 - 604 && pan <= -235) {
            var skip = ((top + SKYLINE_HEIGHT - 233 - topEdge)/down).toNumber() - 2;
            if (skip > 0 && skip < ORBIT_SIZE) {
                gridGround[:bitmapY] = skip;
                gridGround[:bitmapHeight] = ORBIT_SIZE - skip;
                dc.drawBitmap2(0, 0, nadir, gridGround);
            } else { dc.drawBitmap2(0, 0, nadir, options); }
        } else { dc.drawBitmap2(0, 0, nadir, options); }
        if (top > -294) {
            matrix.setMatrix([c, -s, 233+c*pan-s*(top-233), s, c, 233+s*pan+c*(top-233)]);
            dc.drawBitmap2(0, 0, city, options);
        }
        var bend = title || r.longRun || r.course.route != null ? 0.0 : circuit[0]*u;
        if (!title) {
            var faces = gridFaces;
            var count = faces.size();
            var at = frame*6;
            for (var j = 0; j < count; j++) {
                var face = faces[j];
                matrix.setMatrix(face.slice(at,at+6) as GridTransform);
                dc.drawBitmap2(0, 0, gridPaint[j], options);
            }
        }
        drawTowers(pose, dc, matrix, blocks, options);
        var p;
        if (title) {
            p = 1.84 * 68/lens;
            var right = swivel + shift*p;
            for (var i = 0; i < 2; i++) {
                var far = p * 0.17797852;
                var centre = swivel + shift*far;
                var width = 248*p;
                var x = centre-width;
                var y = h + rise*far-233;
                var sx = width/98;
                var sy = (rise*(p-far)+1.4)/56;
                var slant = (right-centre)/56;
                matrix.setMatrix([sx*c, slant*c-sy*s, 233+c*x-s*y, sx*s, slant*s+sy*c, 233+s*x+c*y]);
                dc.drawBitmap2(0, 0, gridRoad, options);
                if (y < -240) { break; }
                p = far;
                right = centre;
            }
        } else {
            drawGridRoad(frame + (bend == 0 ? 0 : 101), dc, matrix, gridTiles, options);
        }
        var cars = rivals;
        var plate = stall;
        var dist = r.gaps;
        var lines = r.lines;
        var clearance = rise - 34.2647/co;
        var hover = 5.65534*si;
        var slope = high*(412*28/(48.0*68*68));
        var drift = 28*co/(48*68);
        var steep = high*0.35 - behind;
        var overhead = high*0.87 - behind;
        var chase = high*1.52 - behind;
        for (var j = 4; j >= 0; j--) {
            var gap = dist[j];
            var z = gap*co + lens;
            var offset = shift + lines[j]*193;
            if (z > 68 && bend != 0) { offset += bend*(z/68-1)*(z/68-1); }
            p = 68/z;
            var lateral = swivel + offset*p;
            var level = h + rise*p - 233;
            if (level < -272 || lateral.abs() > 292) { continue; }
            var sx = p*2.4;
            var sy = slope*p*p;
            var dx = p*offset*drift*p;
            var left = lateral - sx*30 - dx*24;
            var topY = level - sy*24;
            matrix.setMatrix([sx*c, dx*c-sy*s, 233+c*left-s*topY, sx*s, dx*s+sy*c, 233+s*left+c*topY]);
            dc.drawBitmap2(0, 0, plate, options);
            p = 68/(z-hover);
            lateral = swivel + offset*p;
            level = h+clearance*p-233;
            var x = 233+c*lateral-s*level;
            var y = 233+s*lateral+c*level;
            var id = gap < steep ? 9 : (gap < overhead ? 8 : (gap < chase ? 7 : 0));
            var w = p*(id == 0 ? 1.47 : 2.45);
            var ox = id == 0 ? 32 : 20;
            var oy = id == 0 ? 16 : 19;
            var cw = c*w;
            var sw = s*w;
            matrix.setMatrix([cw, -sw, x-ox*cw+oy*sw, sw, cw, y-ox*sw-oy*cw]);
            dc.drawBitmap2(0, 0, cars[j][id], options);
        }
        var height = title ? 30 : 35;
        p = 68/(lens-height*(68.0/412)*si);
        var hcar = h + (rise-height/co)*p-233;
        var x = 233 + c*(swivel+shift*p) - s*hcar;
        var y = 233 + s*(swivel+shift*p) + c*hcar + (title ? 1.5*(Math.sin(ms*0.009) as Float) : 0);
        var scale = p * (title ? 0.68 + 0.10*u : 0.68);
        film.arrive(dc, x, y, scale*c, scale*s, frame, sway, title);
    }

    private function bearing(offset as Float, tangent as Float) as Float {
        return Math.atan2(tangent - offset, 466 + tangent*offset/466).toFloat() * (45/3.141593);
    }

    private function lowPose(view as Float, rise as Float) as Number {
        var yaw = view.abs();
        if (rise > 86.4) {
            var close = (yaw * 0.5 + 0.5).toNumber();
            return close > 5 ? 23 : 18 + close;
        }
        var i = (yaw > 6 ? yaw * 0.5 + 3.5 : yaw + 0.5).toNumber();
        return (i > 8 ? 8 : i) + (rise > 36.7 ? 9 : 0);
    }

    private function grid(dc as Graphics.Dc, r as Race, z as Float, h as Float,
        bend as Float, parked as Boolean) as Void {
        var cars = rivals;
        var base = r.startGaps;
        var line = GRID_LINES;
        var height = roadRise;
        var matrix = xf;
        var options = opts;
        var plate = stall;
        var lowCars = low;
        var tilt = roll;
        var pan = camera;
        var floor = depthFloor;
        var clip = parked ? 23.0 : height*68/(466 + 233*tilt.abs() - h) - 14;
        if (clip < 23) { clip = 23.0; }
        for (var j = 4; j >= 0; j--) {
            var depth = z + base[j];
            if (depth < clip) { break; }
            var p = 68/depth;
            var offset = (line[j]*193-pan)*p;
            var tangent = 0.0;
            if (p < 1 && bend != 0) {
                var far = 1-p;
                if (floor < 1) {
                    var arc = bend*far/p;
                    tangent = 2*arc;
                    offset += arc*far;
                } else {
                    offset += bend*far*far;
                    tangent = bend*(1-p*p);
                }
            }
            var rise = height*p;
            var slope = p*(28.0/(48*68));
            var sy = rise*slope;
            if (sy >= 0.52) {
                var sx = p*2.4;
                var dx = (offset-tangent)*slope;
                var left = offset - sx*30 - dx*24;
                var y = h+rise;
                if (tilt == 0) {
                    matrix.setMatrix([sx, dx, 233+left, 0.0, sy, y-sy*24]);
                } else {
                    matrix.setMatrix([sx, dx, 233+left, tilt*sx, sy+tilt*dx, y-sy*24+tilt*left]);
                }
                dc.drawBitmap2(0, 0, plate, options);
            }
            if (parked) {
                var elevation = (height-34.2647)*p;
                var lowAngle = z < 68 && elevation < 124;
                var view = lowAngle ? bearing(offset, tangent) : -offset*0.012;
                var pose = lowAngle ? lowPose(view, elevation) : (view.abs()+0.5).toNumber();
                var k = p*1.47;
                var w = view < 0 ? -k : k;
                var hull = lowAngle ? lowCars[j][pose] : cars[j][pose > 6 ? 6 : pose];
                matrix.setMatrix([w, 0.0, 233+offset-w*(hull.getWidth()/2), 0.0, k, h+elevation-16*k]);
                dc.drawBitmap2(0, 0, hull, options);
            }
        }
    }

    function board(dc as Graphics.Dc, r as Race, ms as Number) as Void {
        var t = ms.toFloat() / BOARD_MS;
        var u = t*t*(3 - 2*t);
        var z = 68 - u*68;
        var h = 133 + (PILOT_HORIZON - 133)*u;
        roadRise = 219 + (PILOT_RISE - 219)*u;
        var top = h.toNumber() - 158;
        if (top > 0) {
            dc.setFill(0xff000000 | NIGHT);
            dc.fillRectangle(0, 0, 466, top);
        }
        drawCity(dc, -69, top, (h + roadRise + 3).toNumber());
        var matrix = xf;
        var options = opts;
        var height = roadRise;
        var at = u * 2.125;
        var step = at.toNumber();
        var bend = 0.0;
        if (!r.longRun && r.course.route == null) {
            bend = circuit[step];
            bend += (circuit[step+1] - bend) * (at - step);
        }
        var p = 1.84 + (at - step) * 0.613333;
        if (h + height * p < 466) { p /= 0.31640625; }
        var x = 233.0;
        var tile = step == 0 ? pair : brightPair;
        var flat = bend == 0;
        for (var i = 0; i < 5; i++) {
            var distant = p > 3 || (i > 0 && flat);
            var q = p * (distant ? 0.17797852 : 0.5625);
            var far = 233.0;
            if (q < 1 && !flat) { far += bend*(1-q)*(1-q)/(q < 0.105 ? 0.105 : q); }
            var w = 248*p;
            var rows = distant ? 56 : 32;
            var y = h + height*q;
            if (y < 466) {
                matrix.setMatrix([w/(distant ? 98 : 63), (x-far)/rows, far-w, 0.0, (height*(p-q)+1.4)/rows, y]);
                dc.drawBitmap2(0, 0, distant ? gridRoad : tile, options);
            }
            x = far;
            p = q;
            if (x - 248*p > 466 || p < 0.05) { break; }
        }
        if (z > 5 && h + height * 68 / (z+5) < 466) {
            p = 68/z;
            var width = 409*p;
            var deep = height * p*p * (10.0/68);
            matrix.setMatrix([width/208, 0.0, 233 - width*0.5, 0.0, deep/24, h + height*p - deep*0.5]);
            dc.drawBitmap2(0, 0, checker, options);
        }
        if (r.finishMetres > 310) {
            var far = 68 / (z + 322);
            var near = 68 / (z + 298);
            var lane = r.padLane*193;
            var x1 = 233 + lane*far + bend*(1-far)*(1-far)/far;
            var x2 = 233 + lane*near + bend*(1-near)*(1-near)/near;
            var width = 386*PAD_HALF_WIDTH*near;
            matrix.setMatrix([width/48, (x2-x1)/28, x1-width*0.5, 0.0, height*(near-far)/28, h+height*far]);
            dc.drawBitmap2(0, 0, accel[0], options);
        }
        grid(dc, r, z, h, bend, true);
        film.board(dc, ms, ms * 36 / BOARD_MS);
    }

    private function clearNight(dc as Graphics.Dc) as Void {
        dc.setColor(Graphics.COLOR_WHITE, NIGHT);
        dc.clear();
    }

    private function drawCity(dc as Graphics.Dc, pan as Number, top as Number, bottom as Number) as Void {
        var edge = top + SKYLINE_HEIGHT;
        if (edge < bottom) {
            dc.setClip(0, edge, 466, bottom - edge);
            dc.drawScaledBitmap(pan, top + GROUND_TOP, 604, GROUND_HEIGHT, nadir);
            dc.clearClip();
        }
        dc.drawBitmap(pan, top, city);
    }

    private function skyline(dc as Graphics.Dc, r as Race, track as Course, bottom as Number) as Void {
        var pan = -69 - (r.bend * 40 + r.line * 15).toNumber();
        var top = horizon - 158;
        var c = 1.0;
        var s = 0.0;
        if (track.spin != 0) {
            c = (Math.cos(track.spin) as Float);
            s = -(Math.sin(track.spin) as Float);
            if (s.abs() > 0.59) {
                var mx = 233 + c*(pan + 69) - s*(top + 50);
                var my = 233 + s*(pan + 69) + c*(top + 50);
                var right = (s > 0) == (c > 0);
                var sine = right ? 0.8660254 : -0.8660254;
                var a = (c*0.5 + s*sine) * 3.6;
                var b = (s*0.5 - c*sine) * 3.6;
                if ((pan + 69)*(pan + 69) + (top + 50)*(top + 50) > 52*52) { clearNight(dc); }
                xf.setMatrix([a, -b, mx-80*(a-b), b, a, my-80*(a+b)]);
                dc.drawBitmap2(0, 0, right ? bankRight : bankLeft, opts);
                return;
            }
            if (top > -2 || top < -98 || pan > -2 || pan < -136) {
                clearNight(dc);
            }
        } else {
            var rise = (Math.sin(track.pitch) as Float);
            if (Math.cos(track.pitch) < 0) { c = -1.0; }
            top += c * rise * (rise > 0 ? 536 : 662);
            var cityTop = c > 0 ? top.toNumber() : -100-top.toNumber();
            var first = 0;
            var after = bottom;
            if (pan > -137 && pan < -1) {
                if (cityTop >= -50) { after = cityTop + 2; }
                else { first = cityTop + 564; }
            }
            if (after > bottom) { after = bottom; }
            if (after > first) {
                dc.setClip(0, first, 466, after-first);
                dc.drawScaledBitmap(-2, -2, 470, 470, rise > 0 ? zenith : nadir);
                var tint = (255 - 540 * rise.abs()).toNumber();
                if (tint > 0) {
                    dc.setFill((tint << 24) | NIGHT);
                    dc.fillRectangle(0, first, 466, after-first);
                }
                if (bottom < 466) { dc.setClip(0, 0, 466, bottom); }
                else { dc.clearClip(); }
            }
        }
        var x = 233 + c * (pan - 233) - s * (top - 233);
        var y = 233 + s * (pan - 233) + c * (top - 233);
        if (top + SKYLINE_HEIGHT < 467 && top + GROUND_TOP + GROUND_HEIGHT > 0) {
            xf.setMatrix([c*(604.0/ORBIT_SIZE), -s*GROUND_SCALE, x - s*GROUND_TOP,
                s*(604.0/ORBIT_SIZE), c*GROUND_SCALE, y + c*GROUND_TOP]);
            dc.drawBitmap2(0, 0, nadir, visibleGround);
        }
        if (top < 466 && top > -SKYLINE_HEIGHT) {
            xf.setMatrix([c, -s, x, s, c, y]);
            dc.drawBitmap2(0, 0, city, scenery);
        }
    }

    private function helix(scale as Float) as Void {
        var ahead = 1 - scale;
        var bank = twist * ahead * (1 - 0.5 * scale);
        var width = scale * 248;
        var half = width * (Math.cos(bank) as Float);
        var tilt = roll;
        var offset = curve + scale * (helixSlope + scale * helixBow);
        px = 233 + offset;
        py = horizon + roadRise * scale + tilt * offset;
        dx = half;
        dy = width * (Math.sin(bank) as Float) * bankScale + tilt * half;
    }

    private function project(track as Course, gap as Float) as Void {
        if (gap > 0 && twist != 0) {
            scaleAt = 68.0 / (68 + gap);
            helix(scaleAt);
            return;
        }
        var z = gap;
        var lift = 0.0;
        var entryBend = 0.0;
        if (gap > 0 && track.stunt == LOOP) {
            var phase = track.phase;
            var span = track.span;
            var t = phase + gap / span;
            if (t > 0) {
                var tail = 0.0;
                if (t > 1) { t = 1.0; tail = gap - (1 - phase) * span; }
                var angle = t * 6.283185 - track.pitch;
                var rad = span * 0.159155;
                if (angle > 2.8) { angle = 2.8; tail = 0.0; }
                var sin = (Math.sin(angle) as Float);
                var cos = (Math.cos(angle) as Float);
                z = sin * rad + cos * tail;
                if (phase < 0) {
                    var approach = -phase * span / 68;
                    z -= phase * span;
                    if (depthFloor < 1) { entryBend = curve * approach * (2 * z / 68 - approach); }
                }
                lift = rad * (1 - cos) + sin * tail;
            }
        }
        var p = 68.0 / (68 + z);
        var x = lift > 0 || gap <= 0 ? 233 + (1.2 * lift - camera + entryBend) * p : roadX(p);
        var height = (roadRise - 6.853 * lift) * p;
        if (p > 1.26) {
            x += (p - 1.26) * frontShift;
            height += (p - 1.26) * frontRise;
        }
        var tilt = roll;
        var width = 248 * p;
        px = x;
        py = horizon + height + tilt * (x - 233);
        dx = width;
        dy = tilt * width;
        scaleAt = p;
    }

    private function stuntRoad(dc as Graphics.Dc, track as Course) as Void {
        var frame = ((depth - 1.84) * (4.0 / 0.613333)).toNumber() & 3;
        var front = nearTri[frame];
        var back = farTri[frame];
        var matrix = xf;
        var options = opts;
        var p = 1.26 * 0.5625 * 0.5625 * 0.5625;
        var farScale = 0.0;
        if (track.stunt == CORKSCREW) {
            var radius = track.tubeEnd > 0 ? 329 : 326;
            farScale = mouthRadius > 0 ? mouthRadius / radius : 0.04;
            p *= 0.5625 * (1 - farScale / 1.26);
            helix(farScale);
        } else if (mouthRadius > 0) {
            px = mouthX;
            py = mouthY + mouthRadius * (track.tubeEnd > 0 ? 1.0 : 0.65) + roll * (px - 233);
            dx = mouthRadius * 0.76;
            dy = dx * roll;
        } else {
            project(track, track.phase < 0 ? 320 + 0.45 * (320 + track.phase * track.span) : 68 / p - 68);
        }
        var centreX = px;
        var centreY = py;
        var widthX = dx;
        var widthY = dy;
        var ax = centreX - widthX;
        var ay = centreY - widthY;
        var bx = centreX + widthX;
        var by = centreY + widthY;
        var horizontal = widthX / 64;
        var vertical = widthY / 64;
        for (var i = farScale > 0 ? 4 : 3; i > 0; i--) {
            p *= 1.7777778;
            if (i == 1) {
                centreX = 233 - camera * 1.26;
                centreY = horizon + roadRise * 1.26 + roll * (centreX - 233);
                widthX = 248 * 1.26;
                widthY = roll * widthX;
            } else {
                if (farScale > 0) { helix(farScale + p); }
                else { project(track, 68 / p - 68); }
                centreX = px;
                centreY = py;
                widthX = dx;
                widthY = dy;
            }
            var cx = centreX - widthX;
            var cy = centreY - widthY;
            var ex = centreX + widthX;
            var ey = centreY + widthY;
            var nextX = widthX / 64;
            var nextY = widthY / 64;
            if (cy >= -3 || ey >= -3 || ay >= -3 || by >= -3) {
                matrix.setMatrix([horizontal, (cx-ax)/32, ax, vertical, (cy-ay+1.2)/32, ay]);
                dc.drawBitmap2(0, 0, back, options);
                matrix.setMatrix([nextX, (ex-bx)/32, bx-2*widthX, nextY, (ey-by+1.2)/32, by-2*widthY]);
                dc.drawBitmap2(0, 0, front, options);
            }
            horizontal = nextX;
            vertical = nextY;
            ax = cx;
            ay = cy;
            bx = ex;
            by = ey;
        }
        var pilot = advance > 0;
        var width = pilot ? 248 * 1.26 / 0.17797852 : 248 * 2.24;
        var length = pilot ? (1.26 / 0.17797852 - 1.26) / 56 : (2.24 - 1.26) / 32;
        var step = (frontShift - camera) * length;
        var sx = width / (pilot ? 98 : 63);
        var sy = (roadRise + frontRise)*length + (pilot ? 1.0/56 : 1.0/32);
        var tilt = roll;
        matrix.setMatrix([sx, step, centreX - width, tilt*sx, sy + tilt*step, centreY - width*tilt]);
        dc.drawBitmap2(0, 0, pilot ? gridRoad : ((section & 1) == 0 ? pair : brightPair), options);
    }

    private function strip(pads as Array<Graphics.BufferedBitmap>?, far as Float, near as Float) as Graphics.BufferedBitmap {
        if (pads == null) { return checker; }
        var end = pads.size() - 1;
        var n = (11.5 - 12 * far / near).toNumber();
        return pads[n < 0 ? 0 : (n > end ? end : n)];
    }

    private function stuntMarker(dc as Graphics.Dc, track as Course, back as Float, front as Float, lane as Float, pads as Array<Graphics.BufferedBitmap>?) as Void {
        project(track, back);
        var far = scaleAt;
        var u = lane * 193 / 248;
        var x = px + u * dx;
        var y = py + u * dy;
        if (y < -150) { return; }
        var ax = dx;
        var ay = dy;
        project(track, front);
        var weight = (pads == null ? 0.825 : 0.28) / (far + scaleAt);
        var w = (ax + dx) * weight * scaleAt;
        var h = (ay + dy) * weight * scaleAt;
        var tile = strip(pads, far, scaleAt);
        var cols = tile.getWidth();
        var rows = tile.getHeight();
        xf.setMatrix([w * 2 / cols, (px + u * dx - x) / rows, x - w,
            h * 2 / cols, (py + u * dy - y) / rows, y - h]);
        dc.drawBitmap2(0, 0, tile, opts);
    }

    function clearGrid() as Void {
        gridFaces = [];
        gridPaint = [];
    }

    function prepareGrid(r as Race) as Void {
        clearGrid();
        if (r.elapsed >= -COUNTDOWN_MS || r.course.channel != 0) { return; }
        var tunnel = r.course.entry * 32;
        var origin = r.lapMetres / 64;
        var turns = !r.longRun && r.course.route == null;
        var dock = gridEyes[100];
        var frames = gridEyes.size()/2;
        var frontDepth = BLOCK_METRES / dock[3];
        var sideDepth = 32.0 / dock[3];
        for (var i = turns ? 1 : 2; i >= 1; i--) {
            var d = BLOCK_METRES*i;
            if (d >= tunnel) { continue; }
            var seed = district[(i+origin) & 127];
            var side = i == 1 ? 1 : -1;
            var high = 71 + ((seed >> 6) & 255);
            var width = side * (104 + ((seed >> 2) & 63)) / 32.0;
            var offset = side * (316 + (seed & 63));
            var base = i*frontDepth + high*dock[4]*(68.0/412);
            var height = high*dock[3];
            var wall = new [frames*6] as Array<Float>;
            var edge = new [i == 1 && !turns ? frames*6 : 0] as Array<Float>;
            for (var j = 0; j < frames; j++) {
                var eye = gridEyes[j];
                var co = eye[3];
                var pitch = eye[4]*(68.0/412);
                var c = eye[6];
                var s = eye[7];
                var h = eye[8]-233;
                var z = eye[10] + co*base - height*pitch;
                var p = 68/z;
                var x = (eye[5] + offset)*p;
                var y = (eye[9] - height/co)*p;
                if (turns) { x += circuit[0]*eye[0]*(1-p)*(1-p)/p; }
                var left = x*c - (y+h)*s;
                var top = x*s + (y+h)*c;
                var foot = 68/(z + 576*dock[3]*(pitch - eye[0]*dock[4]*(68.0/412)));
                var dy = ((eye[9] + (576*dock[3]-height)/co)*foot - y)/128;
                var lean = x*(foot/p - 1)/128;
                var sx = lean*c-dy*s;
                var sy = lean*s+dy*c;
                var w = width*p;
                var at = j*6;
                wall[at] = w*c;
                wall[at+1] = sx;
                wall[at+2] = left+233;
                wall[at+3] = w*s;
                wall[at+4] = sy;
                wall[at+5] = top+233;
                if (i == 1 && !turns) {
                    var q = -sideDepth*co/(32*(z + sideDepth*co));
                    edge[at] = q*(left+h*s);
                    edge[at+1] = sx;
                    edge[at+2] = left+233;
                    edge[at+3] = q*(top-h*c);
                    edge[at+4] = sy;
                    edge[at+5] = top+233;
                }
            }
            if (edge.size() > 0) { gridFaces.add(edge); gridPaint.add(towerSides[3]); }
            gridFaces.add(wall);
            gridPaint.add(towers[seed >> 14]);
        }
    }

    private function buildings(dc as Graphics.Dc, r as Race) as Void {
        var here = r.distance + advance - (r.lap - 1) * r.lapMetres;
        if (!r.longRun && here >= r.lapMetres) { here -= r.lapMetres; }
        var block = (here.toNumber() + BLOCK_METRES - 64) / BLOCK_METRES;
        var tunnel = entry * 32;
        var slope = roll;
        var bend = curve;
        var matrix = xf;
        var options = opts;
        var districtStart = r.lapMetres / 64;
        var eyeHeight = roadRise + cameraLift;
        for (var i = block + 2; i >= block && i > 0; i--) {
            var front = i * BLOCK_METRES;
            if (front >= tunnel) { continue; }
            var z = 68 + front - here;
            var seed = district[(i + districtStart) & 127];
            var side = (i & 1) == 0 ? -1 : 1;
            var q = 68.0 / (z + 32);
            var offset = side * (316 + (seed & 63)) - camera;
            var farX = 233 + offset * q;
            if (q < 1) { farX += bend * (1 - q) * (1 - q) / (q < depthFloor ? depthFloor : q); }
            if (farX < 0 || farX > 466) { continue; }
            var p = 68.0 / z;
            var x = 233 + offset * p;
            if (p < 1) { x += bend * (1 - p) * (1 - p) / (p < depthFloor ? depthFloor : p); }
            var roofLevel = eyeHeight - (71 + ((seed >> 6) & 255));
            var top = horizon + roofLevel * p + slope * (x - 233);
            var span = x - farX;
            var roofHeight = roofLevel * (p - q);
            var drop = roofHeight + slope * span;
            var sx = side * (104 + ((seed >> 2) & 63)) * p / 32;
            var taper = z < 128 ? (z < 82 ? 0 : 1) : (z < 235 ? 2 : 3);
            if (roofHeight > 1) {
                matrix.setMatrix([sx, span / 16, farX, slope * sx, (drop + 1) / 16, top - drop]);
                dc.drawBitmap2(0, 0, roofs[taper], options);
            }
            if (span * side > 1) {
                matrix.setMatrix([-span / 32, 0.0, x, -drop / 32, 4.5 * p, top]);
                dc.drawBitmap2(0, 0, towerSides[taper], options);
            }
            if (x >= 0 && x <= 466) {
                matrix.setMatrix([sx, 0.0, x, slope * sx, 4.5 * p, top]);
                dc.drawBitmap2(0, 0, towers[seed >> 14], options);
            }
        }
    }

    private function backdrop(dc as Graphics.Dc, r as Race, track as Course, time as Number, boost as Float, fraction as Float, cylinderRoad as Boolean, bottom as Number) as Void {
        mouthRadius = 0.0;
        if (cylinderRoad && track.stunt == TUBE && tubeLeft > 224) {
            if (advance == 0 || section <= entry + 2) { clearNight(dc); }
            cylinder(dc, r, track, fraction);
            return;
        }
        var toCity = track.cityAt - section - fraction;
        var pitched = track.pitch != 0;
        var space = (section > exit - STRIPS || toCity < 12) && toCity > 0 && !pitched && track.spin == 0;
        var remaining = exit - section;
        var enclosed = space && section >= entry && remaining > 0;
        if (enclosed && remaining > 6 && !cylinderRoad) {
            clearNight(dc);
        } else if (space) {
            var window = enclosed && (cylinderRoad ? tubeLeft > 160 : remaining > 1);
            if (window) {
                var far = 68.0 / (68 + (cylinderRoad ? tubeLeft : (remaining - fraction) * 32));
                var left = roadX(far);
                var high = horizon + (cylinderRoad ? tubeRise + 123 : roadRise - 206) * far + roll * (left - 233);
                var half = (WALL_RADIUS * far * 1.28).toNumber() + 5;
                var height = half + (half * roll.abs()).toNumber();
                clearNight(dc);
                dc.setClip(left.toNumber() - half, high.toNumber() - height, half * 2, height * 2);
            }
            sun.strikes = track.sky;
            var zoom = section < entry ? 1.0 : (section + fraction - exit + 4) * 0.25;
            if (cylinderRoad && tubeLeft > 160) { sun.distant(dc, time); }
            else { sun.drawAtZoom(dc, time, track.stunt == JUMP || toCity < 12 || zoom < 0 ? 0.0 : (zoom > 1 ? 1.0 : zoom)); }
            if (window) { dc.clearClip(); }
        } else if (!pitched && track.spin == 0 && section >= entry && toCity >= 15) {
            clearNight(dc);
        }
        if (pitched || track.spin != 0) {
            skyline(dc, r, track, bottom);
        } else if (section < entry || toCity < 15) {
            var pan = -69 - (r.bend * 40 + r.line * 15).toNumber();
            var top = (horizon - 158).toNumber();
            if (space) {
                var t = toCity / 15;
                top += ((466 - top) * t * t * t).toNumber();
                var haze = (255 * (1 - t) * (1 - t) * (1 + 2 * t)).toNumber();
                if (haze > 0) {
                    dc.setFill((haze << 24) | NIGHT);
                    dc.fillRectangle(0, 0, 466, top + 138);
                }
            } else if (pan > 0 || pan < -138 || top < -100) {
                clearNight(dc);
            } else if (top > 0) {
                dc.setFill(0xff000000 | NIGHT);
                dc.fillRectangle(0, 0, 466, top);
            }
            drawCity(dc, pan, top, bottom);
        }
        if (!space && !stunt && section < entry && track.channel == 0) { buildings(dc, r); }
        var ahead = entry - section;
        if (ahead > 17 || section > exit) { return; }
        var lift = 0.0;
        if (pitched) {
            if (track.phase < 0.75) { return; }
            lift = (1 - track.phase) * 1800;
        }
        if (cylinderRoad) {
            if (tubeLeft > 224) { cylinder(dc, r, track, fraction); }
            return;
        }
        if (ahead >= STRIPS || (stunt && ahead >= 9)) {
            var p = 68.0 / (68 + 32 * (ahead - fraction));
            var radius = 329 * p;
            var x = roadX(p);
            var y = horizon + (roadRise - 206) * p - lift;
            mouthX = x;
            mouthY = y;
            mouthRadius = radius;
            var size = (radius * 2.56 + 0.5).toNumber();
            dc.drawScaledBitmap((x - size * 0.5).toNumber(), (y + roll * (x - 233) - size * 0.5).toNumber(),
                size, size, farPortal);
        } else {
            bore(dc, time, boost, lift, fraction);
        }
    }

    private function framePortal(dc as Graphics.Dc, x as Float, y as Float, radius as Float) as Void {
        mouthX = x;
        mouthY = y;
        mouthRadius = radius;
        var k = radius * (2.56 / 192);
        var left = x - radius * 1.28;
        var top = y - radius * 1.28;
        xf.setMatrix([k, 0.0, left, roll * k, k, top + roll * (left - 233)]);
        dc.drawBitmap2(0, 0, portal, opts);
    }

    private function roadX(p as Float) as Float {
        if (p >= 1) { return 233 - camera * p; }
        var far = 1 - p;
        return 233 - camera * p + curve * far * far / (p < depthFloor ? depthFloor : p);
    }

    private function cylinder(dc as Graphics.Dc, r as Race, track as Course, fraction as Float) as Void {
        var first = section > entry ? section : entry;
        var last = track.tubeEnd;
        var count = last - first;
        var lowEye = advance > 0 && first > entry;
        var h = horizon;
        var rise = tubeRise;
        var bend = tubeBend;
        var matrix = xf;
        var lamp = lighting;
        var hues = GATE_RAMP;
        var shift = camera;
        if (count <= 7) {
            if (tubeLeft < -22) { return; }
            var p = 68.0 / (68 + tubeLeft);
            var size = WALL_RADIUS * p;
            var x = 233 - shift*p;
            if (tubeLeft > 0) { x += curve * (1-p)*(1-p)/(p < depthFloor ? depthFloor : p); }
            var y = h + (rise + 123)*p;
            framePortal(dc, x, y, size);
            if (tubeLeft > 160) {
                var shade = ((tubeLeft - 160) * 3.98).toNumber();
                if (shade > 0) {
                    dc.setFill((shade << 24) | NIGHT);
                    var half = (size * 1.10).toNumber();
                    dc.fillRectangle(x.toNumber()-half, y.toNumber()-half, 2*half, 2*half);
                }
            }
            var wall = sleeve;
            var pivotX = (SLEEVE_SCALE * 44) + shift;
            var pivotY = (SLEEVE_SCALE * 44) - rise;
            var rim = 80;
            var gap = tubeLeft;
            if (lowEye) { first--; }
            var end = last - 1;
            for (var i = end; i >= first; i--) {
                gap -= 32;
                var scale = 68.0 / (68 + gap);
                var dx = 233 + bend*gap*(1-scale) - pivotX*scale;
                var dy = h - (pivotY - rim)*scale;
                rim = i == end ? 13 : 0;
                var k = SLEEVE_SCALE * scale;
                matrix.setMatrix([k, 0.0, dx, 0.0, k, dy]);
                lamp[:tintColor] = hues[(i & 15) << 1];
                dc.drawBitmap2(0, 0, wall, lamp);
            }
            return;
        }
        var gap = first == entry ? tubeStart : -fraction * 32;
        if (lowEye) {
            first--;
            count++;
            gap -= 32;
        }
        var slope = roll;
        var color = first * 2;
        var wall = tubeWall;
        var correction = 0.0;
        if (tubeStart > 0 && track.route == null && !r.longRun) {
            var distance = tubeStart + 68;
            correction = 3200 * tubeStart / (distance * distance);
        }
        var limit = first + (count < 9 ? count - 1 : 8);
        var edge = 10000.0;
        var side = bend < 0 ? -1 : 1;
        var throat = entry;
        var straightStart = throat + 3;
        var straightEnd = last - 2;
        for (var i = first; i <= limit; i++) {
            var p = 68.0 / (68 + gap);
            var radius = WALL_RADIUS * p + correction;
            var dx = bend * gap * (1 - p);
            var width = radius;
            var rim = 0.0;
            if (i < straightStart) { rim = (i == throat ? 123 : (i == throat+1 ? 80 : 13)) * p; }
            if (i >= straightEnd) { rim = (i == straightEnd ? 13 : 80) * p; }
            if (side*dx + radius > edge) {
                width = (edge - side*dx + radius) * 0.5;
                if (width < radius * 0.68) { width = radius * 0.68; }
                dx = side * (edge - width);
            }
            edge = side*dx + width;
            lamp[:tintColor] = hues[color & 31];
            if (i == first && lowEye) {
                var outer = SLEEVE_SCALE * 0.975 * p;
                matrix.setMatrix([outer, 0.0, 233+dx-shift*p-44*outer, 0.0, outer, h+rise*p+rim-44*outer]);
                dc.drawBitmap2(0, 0, sleeve, lamp);
            }
            var k = width * 0.0125;
            var left = 233 + dx - shift*p - width;
            matrix.setMatrix([k, 0.0, left, slope*k, radius*0.0125, h+rise*p+rim-radius+slope*(left-233)]);
            dc.drawBitmap2(0, 0, wall, lamp);
            if (i == throat && radius < 490) { framePortal(dc, 233+dx-shift*p, h+rise*p+rim, radius); }
            gap += 32;
            color += 2;
        }
    }

    private function tubeRoad(dc as Graphics.Dc, track as Course) as Void {
        var p;
        if (tubeStart > -32) {
            p = 68.0 / (68 + tubeStart);
            platform(dc, bowlIn, p, p * 0.5625, 0.0);
            while (p < (advance > 0 ? 4.9 : 1.74)) {
                platform(dc, brightPair, p / 0.5625, p, 0.0);
                p /= 0.5625;
            }
        } else if (tubeLeft < 224) {
            p = 68.0 / (68 + tubeLeft);
            if (advance > 0) { platform(dc, gridRoad, p / 0.17797852, p, 0.0); }
            else { platform(dc, bowlOut, p / 0.5625, p, 0.0); }
            while (p > 0.05) {
                platform(dc, pair, p, p * 0.5625, 0.0);
                p *= 0.5625;
            }
        }
    }

    private function bore(dc as Graphics.Dc, time as Number, boost as Float, lift as Float, fraction as Float) as Void {
        var color = section * 2 + time / 165;
        var front = 2 + ((1 - boost) * (1 - boost) * STRIPS).toNumber();
        var lamp = lighting;
        var hues = GATE_RAMP;
        var matrix = xf;
        var slope = roll;
        var h = horizon;
        var start = entry - section;
        var end = exit - section;
        var i = start > 0 ? start : 0;
        var count = start > 6 ? 3 : 6;
        var last = i + count < end ? i + count : end;
        var colors = lamps;
        var z = 68 + (i - fraction) * 32;
        var leftEdge = -466.0;
        var rightEdge = 932.0;
        var bend = curve;
        var floor = depthFloor;
        var shift = camera;
        var close = rib;
        var distant = farRib;
        var dy = roadRise - 206;
        for (; i <= last; i++) {
            var closing = i == last && end > i;
            var hoop = closing ? cap : (i < 3 ? close : distant);
            var tint = i == front ? 0xfff7cd : (i == front + 1 ? 0xffb735 : hues[(color + i * 2) & 31]);
            var p = 68.0 / z;
            var radius = 329 * p;
            var far = p > 1 ? 0.0 : 1 - p;
            var x = 233 - shift * p + bend * far * far / (p < floor ? floor : p);
            var y = h + dy * p - lift;
            if (i == 0 && start < 0 && end > 0) {
                var lateral = shift.abs()*p;
                var high = 233 - y;
                var clearance = radius - 235 - 233*slope.abs();
                if (clearance <= 0 || high*high + lateral*lateral >= clearance*clearance) {
                    var size = radius * 2;
                    var k = size / 128;
                    matrix.setMatrix([k, 0.0, x-size, slope*k, k, y-size+slope*(x-size-233)]);
                    var lining = lit;
                    lining[:tintColor] = (hues[(color - 2) & 31] >> 1) & 0x7f7f7f;
                    dc.drawBitmap2(0, 0, close, lining);
                }
            }
            var left = x - radius;
            var right = x + radius;
            if (left < leftEdge) { left = leftEdge; }
            if (right > rightEdge) { right = rightEdge; }
            if (right <= left) { break; }
            leftEdge = left;
            rightEdge = right;
            var unit = closing ? 1.0 / 32 : (i < 3 ? 0.0078125 : 0.020833333);
            var scale = (right - left) * 0.5 * unit;
            matrix.setMatrix([scale, 0.0, left, slope * scale, radius * unit, y - radius + slope * (left - 233)]);
            lamp[:tintColor] = tint;
            dc.drawBitmap2(0, 0, hoop, lamp);
            if ((i == start || i == end) && radius < 490) { framePortal(dc, (left + right) * 0.5, y, radius); }
            if (i < STRIPS) { colors[i] = tint; }
            z += 32;
        }
        if (stunt) { return; }
        for (; i < STRIPS; i++) { colors[i] = i == 0 ? hues[color & 31] : colors[i-1]; }
    }

    private function divide(track as Course, gap as Float) as Float {
        var along = gap - track.channelGap;
        var edge = along < track.channelMetres * 0.5 ? along : track.channelMetres - along;
        if (edge <= 0) { return 0.0; }
        if (edge >= 160) { return 1.0; }
        var t = edge / 160;
        return t * t * (3 - 2 * t);
    }

    private function forkRoad(dc as Graphics.Dc, track as Course) as Void {
        var p = depth;
        var begin = 0;
        if (advance > 0) { p /= 0.31640625; begin = -2; }
        var x = 233 - camera * p;
        var matrix = xf;
        var options = opts;
        var h = horizon;
        var slope = roll;
        var rise = roadRise + cameraLift;
        var full = track.channelGap < -200 && track.channelGap + track.channelMetres > 420;
        var split = full ? 1.0 : divide(track, 68.0 / p - 68);
        var normal = pair;
        var fast = rush;
        for (var i = begin; i < 6; i++) {
            var q = p * 0.5625;
            var top = roadX(q);
            var far = full && i < 4 ? 1.0 : divide(track, 68.0 / q - 68);
            var y = h + rise * q;
            var stretch = (rise * (p-q) + 1.25) / 32;
            if (split == 0 && far == 0) {
                var left = top - 248*p;
                var sx = 248*p / 63;
                var shear = (x - top) / 32;
                matrix.setMatrix([sx, shear, left, slope*sx, stretch+slope*shear, y+slope*(left-233)]);
                dc.drawBitmap2(0, 0, normal, options);
            } else {
                var topShift = far * q;
                var shift = split * p - topShift;
                var wide = 143*p;
                var narrow = 105*p;
                var left = top - 105*q - 94*topShift - wide;
                var sx = wide / 63;
                var shear = (x-top - 105*(p-q) - 94*shift) / 32;
                matrix.setMatrix([sx, shear, left, slope*sx, stretch+slope*shear, y+slope*(left-233)]);
                dc.drawBitmap2(0, 0, normal, options);
                left = top + 143*q + 94*topShift - narrow;
                sx = narrow / 63;
                shear = (x-top + 143*(p-q) + 94*shift) / 32;
                matrix.setMatrix([sx, shear, left, slope*sx, stretch-2*shift+slope*shear, y-64*topShift+slope*(left-233)]);
                dc.drawBitmap2(0, 0, fast, options);
            }
            x = top;
            p = q;
            split = far;
        }
    }

    private function bankAt(gap as Float) as Float {
        var edge = gap - bankStart;
        var remaining = bankEnd - gap;
        if (remaining < edge) { edge = remaining; }
        if (edge <= 0) { return 0.0; }
        if (edge >= bankRamp) { return 174.0; }
        var t = edge / bankRamp;
        return 174*t*t*(3 - 2*t);
    }

    private function halfPipe(dc as Graphics.Dc, fraction as Float) as Void {
        var matrix = xf;
        var options = opts;
        var tilt = roll;
        var h = horizon;
        var rise = roadRise + cameraLift;
        var phase = section % 4 + fraction;
        var p = 1.74 * (Math.pow(1.333333, phase) as Float);
        var begin = 0;
        if (advance > 0 && p < 4.9) { p /= 0.31640625; begin = -1; }
        var x = 233 - camera*p;
        var bottom = pipeFloor;
        var near = bankAt(68/p - 68);
        var pan = camera;
        var turn = curve;
        var bottomLimit = 466 + tilt.abs()*233;
        var endAt = bankEnd;
        var fullFrom = bankStart + bankRamp;
        var fullTo = endAt - bankRamp;
        var highTile = bankTile;
        var foot = bankFoot;
        var lip = bankLip;
        for (var i = begin; i < 3; i++) {
            var q = p * 0.31640625;
            var d = 1 - q;
            var top = 233 - pan*q;
            if (d > 0) { top += turn*d*d; }
            var y = h + rise*q;
            var metres = 68 / q - 68;
            var far = metres >= fullFrom && metres <= fullTo ? 174.0 : bankAt(metres);
            var height = rise*(p-q) + 1.3;
            if (near == 0 && far == 0 && endAt < metres) {
                var end = p*0.17797852;
                var cx = roadX(end);
                var left = cx - 248*p;
                var sx = 248*p / 98;
                var shear = (x - cx) / 56;
                matrix.setMatrix([sx, shear, left, sx*tilt, (rise*(p-end)+1.3)/56+tilt*shear, h+rise*end+tilt*(left-233)]);
                dc.drawBitmap2(0, 0, gridRoad, options);
                if (end < 0.08) { break; }
                q = end;
                top = cx;
            } else {
                var shear = (x-top)/42;
                var sy = height/42;
                if (y < bottomLimit) {
                    var scale = 68*p/48;
                    var left = top - 68*p;
                    matrix.setMatrix([scale, shear, left, scale*tilt, sy+tilt*shear, y+tilt*(left-233)]);
                    dc.drawBitmap2(0, 0, bottom, options);
                }
                var offset = 66*q;
                var skew = 66*(p-q)/42;
                var sx = p * 1.895833;
                var delta = (far-near)*p;
                var split = delta > 9 || delta < -9;
                var wall = (near*p + (split ? 0 : delta * 0.2967))/96;
                var side = split ? foot : highTile;
                var tiltX = sx*tilt;
                var a = top - offset;
                var b = top + offset;
                var low = shear-skew;
                var high = shear+skew;
                var ya = y+tilt*(a-233);
                var yb = y+tilt*(b-233);
                var lo = sy+tilt*low;
                var hi = sy+tilt*high;
                matrix.setMatrix([-sx, low, a, -wall-tiltX, lo, ya]);
                dc.drawBitmap2(0, 0, side, options);
                matrix.setMatrix([sx, high, b, -wall+tiltX, hi, yb]);
                dc.drawBitmap2(0, 0, side, options);
                if (split) {
                    wall = far*p/96;
                    matrix.setMatrix([-sx, low, a, -wall-tiltX, lo+delta/42, ya]);
                    dc.drawBitmap2(0, 0, lip, options);
                    matrix.setMatrix([sx, high, b, -wall+tiltX, hi+delta/42, yb]);
                    dc.drawBitmap2(0, 0, lip, options);
                }
            }
            p = q;
            x = top;
            near = far;
        }
    }

    private function foreground(p as Float, x as Float, height as Float) as Void {
        var left = x - p * (248 / 0.17797852);
        var step = p * ((1/0.17797852 - 1) / 56);
        var sx = p * (248 / (98 * 0.17797852));
        var shear = -camera * step;
        var slope = roll;
        xf.setMatrix([sx, shear, left, slope*sx, height*step + slope*shear + 1.0/56,
            horizon + height*p + slope*(left-233)]);
    }

    private function openRoad(dc as Graphics.Dc) as Void {
        var p = depth;
        var pilot = advance > 0;
        var bend = curve;
        var shift = camera;
        var h = horizon;
        var slope = roll;
        if (pilot) { p *= 0.5625; }
        var bottomX = 233 - shift * p;
        var matrix = xf;
        var options = opts;
        var tile = (section & 1) == 0 ? pair : brightPair;
        var height = roadRise + cameraLift;
        var floor = depthFloor;
        if (pilot) {
            foreground(p, bottomX, height);
            dc.drawBitmap2(0, 0, gridRoad, options);
        }
        for (var i = pilot ? 2 : 0; i < STRIPS; i += 2) {
            var width = 248 * p;
            if (bottomX - width > 466 || bottomX + width < 0) { break; }
            var top = p * 0.5625;
            var far = top > 1 ? 0.0 : 1 - top;
            var topX = 233 - shift * top + bend * far * far / (top < floor ? floor : top);
            var left = topX - width;
            var sx = width / 63;
            var shear = (bottomX - topX) / 32;
            var sy = (height * (p - top) + 1.4) / 32;
            matrix.setMatrix([sx, shear, left, slope * sx, sy + slope * shear,
                h + height * top + slope * (left - 233)]);
            dc.drawBitmap2(0, 0, tile, options);
            bottomX = topX;
            p = top;
        }
    }

    private function ribbon(dc as Graphics.Dc, strips as Number) as Void {
        var start = entry - section;
        var end = exit - section;
        var p = depth;
        var pilot = advance > 0;
        var h = horizon;
        var slope = roll;
        var shift = camera;
        var bend = curve;
        var floor = depthFloor;
        var height = roadRise + cameraLift;
        var insidePair = tunnelPair;
        var insideDeck = tunnelDeck;
        if (pilot) { p *= 0.5625; }
        var bottomX = 233 - shift * p;
        var matrix = xf;
        var options = opts;
        var light = lit;
        var colors = lamps;
        var a = (section & 1) == 0 ? deck : bright;
        var b = (section & 1) == 0 ? bright : deck;
        var longDeck = (section & 1) == 0 ? pair : brightPair;
        if (pilot) {
            foreground(p, bottomX, height);
            dc.drawBitmap2(0, 0, gridRoad, options);
        }
        for (var i = pilot ? 2 : 0; i < strips; i++) {
            var inside = i >= start && i < end;
            var paired = (i & 1) == 0 && i + 1 < strips && i + 1 != start && i + 1 != end;
            if (paired) { i++; }
            var top = p * (paired ? 0.5625 : 0.75);
            var far = top > 1 ? 0.0 : 1 - top;
            var topX = 233 - shift * top + bend * far * far / (top < floor ? floor : top);
            var width = 248 * p;
            var left = topX - width;
            var y = h + height * top;
            var sx = width / (paired ? 63 : 104);
            var rows = paired ? 32 : 48;
            var shear = (bottomX - topX) / rows;
            var sy = (height * (p - top) + 1.4) / rows;
            matrix.setMatrix([sx, shear, left, slope * sx, sy + slope * shear, y + slope * (left - 233)]);
            if (inside) {
                light[:tintColor] = 0x808080 | ((colors[i] >> 1) & 0x7f7f7f);
                dc.drawBitmap2(0, 0, paired ? insidePair : insideDeck, light);
            } else if (paired) {
                dc.drawBitmap2(0, 0, longDeck, options);
            } else {
                dc.drawBitmap2(0, 0, (i & 1) == 0 ? a : b, options);
            }
            bottomX = topX;
            p = top;
        }
    }

    private function platform(dc as Graphics.Dc, tile as Graphics.BufferedBitmap, p as Float, far as Float, lip as Float) as Void {
        var y = horizon + (roadRise + cameraLift - lip) * far;
        if (y > 467 && y > 467 + 233 * roll.abs()) { return; }
        var x = roadX(far);
        var left = x - 248 * p;
        var sx = 496 * p / tile.getWidth();
        var rows = tile.getHeight();
        var shear = (roadX(p) - x) / rows;
        var sy = (horizon + (roadRise + cameraLift) * p - y + 1.0) / rows;
        xf.setMatrix([sx, shear, left, roll * sx, sy + roll * shear, y + roll * (left - 233)]);
        dc.drawBitmap2(0, 0, tile, opts);
    }

    private function jumpRoad(dc as Graphics.Dc, track as Course) as Void {
        var gap = track.launchGap;
        if (track.stunt == TUBE && gap > 192) {
            if (tubeLeft >= 224) { return; }
            var lip = 68 / (68 + gap);
            var base = 68 / gap;
            var rise = roadRise + cameraLift;
            var lead = 1 - lip;
            var near = 1 - base;
            var x = 233 - camera*base + curve*near*near/(depthFloor < 1 ? base : 1.0);
            var farX = 233 - camera*lip + curve*lead*lead/(depthFloor < 1 ? lip : 1.0);
            var tile = ramps[(lead * 8 - 3.5).toNumber()];
            var rows = tile.getHeight();
            var height = (rise - 48)*lip;
            var width = 248*base;
            var matrix = xf;
            var options = opts;
            matrix.setMatrix([2*width/tile.getWidth(), (x-farX)/rows, farX-width,
                0.0, (rise*base-height+1)/rows, horizon+height]);
            dc.drawBitmap2(0, 0, tile, options);
            var deep = base / 0.17797852;
            width = 248*deep;
            matrix.setMatrix([width/98, (233-camera*deep-x)/56, x-width,
                0.0, (rise*(deep-base)+1)/56, horizon+rise*base]);
            dc.drawBitmap2(0, 0, gridRoad, options);
            return;
        }
        var p = 68.0 / (68 + gap + track.jumpSpan);
        if (p > 0.14 || depthFloor == 1) {
            var ratio = p < 1 ? 1 / (1 + p) : 0.5;
            var far = p * ratio;
            for (var i = 0; i < 5 && far > 0.045; i++) {
                platform(dc, pair, far, far * 0.5625, 0.0);
                far *= 0.5625;
            }
            var deckSet = track.narrow ? precision : landings;
            platform(dc, deckSet[ratio >= 0.875 ? 3 : (ratio * 8 - 3.5).toNumber()], p, p * ratio, 0.0);
        }
        if (gap > (advance > 0 ? -55 : -32)) {
            var lip = 68.0 / (68 + gap);
            var taper = lip < 0.5 ? 1 - lip : 0.5;
            p = lip / taper;
            platform(dc, ramps[(taper * 8 - 3.5).toNumber()], p, lip, 48.0);
            if (track.stunt == TUBE) {
                platform(dc, gridRoad, p / 0.17797852, p, 0.0);
                return;
            }
            if (advance > 0 && p < 4.9) {
                platform(dc, gridRoad, p / 0.17797852, p, 0.0);
                p /= 0.17797852;
            }
            while (p < (advance > 0 ? 4.9 : 1.85)) {
                platform(dc, brightPair, p / 0.5625, p, 0.0);
                p /= 0.5625;
            }
        }
    }

    private function wallTile(dc as Graphics.Dc, gap as Float, lane as Float, pads as Array<Graphics.BufferedBitmap>) as Void {
        var half = pads == pit ? PIT_METRES/4 : 12;
        var angle = lane * 3.141593;
        var c = Math.cos(angle) as Float;
        var s = Math.sin(angle) as Float;
        var bend = tubeBend + tubeRate * (gap - 160);
        var yaw = bend * gap / 233;
        var side = Math.sin(yaw) as Float;
        var forward = Math.cos(yaw) as Float;
        var depth = 68 + gap * (1 - yaw*yaw/6) - 47*s*side;
        var back = depth + half*forward;
        var front = depth - half*forward;
        var run = half.toFloat();
        if (gap < 0 && advance > 0) {
            if (back < 12) { return; }
            var limit = back / (pads == pit ? 3.0 : 2.0);
            if (front < limit) {
                front = limit;
                run = (depth - front)/forward;
            }
        }
        var near = 68.0 / front;
        var far = 68.0 / back;
        var u = TILE_RADIUS*s*forward - camera + bend*gap*gap*(1 - yaw*yaw/12)/68;
        var v = TILE_RADIUS*c + tubeRise;
        var sweep = side * (466.0/68);
        var x = (u+half*sweep)*far;
        var bottom = (u-run*sweep)*near;
        var y = horizon + v*far;
        var span = 193 * PAD_HALF_WIDTH * near;
        var tile = strip(pads, far, near);
        var w = tile.getWidth();
        var h = tile.getHeight();
        var dx = span*c*(forward + side*bottom/466);
        var dy = span*(c*side*v*near/466 - s);
        xf.setMatrix([2*dx/w, (bottom-x)/h, 233+x-dx,
            2*dy/w, v*(near-far)/h, y-dy]);
        dc.drawBitmap2(0, 0, tile, opts);
    }

    private function marker(dc as Graphics.Dc, track as Course, gap as Float, lane as Float, pads as Array<Graphics.BufferedBitmap>?) as Void {
        gap -= advance;
        if (gap < -68 && (pads != pit || gap < -84)) { return; }
        if (tubeBlend > 0 && gap >= tubeStart && gap < tubeLeft && pads != null) {
            wallTile(dc, gap, lane, pads);
            return;
        }
        if (track.launchGap < 10000) {
            if (pads != null && gap >= track.launchGap && gap <= track.launchGap + track.jumpSpan) {
                if (gap < -50) { return; }
                var phase = (gap - track.launchGap) / track.jumpSpan;
                var p = 68.0 / (68 + gap);
                var x = roadX(p) + lane * 193 * p;
                var y = horizon + (roadRise - 35 + cameraLift - jumpHeight(phase)) * p + roll * (x - 233);
                var size = (158 * p).toNumber();
                dc.drawScaledBitmap(x.toNumber()-size/2, y.toNumber()-size/2, size, size, pads == pit ? repairGate : gate);
                return;
            }
        }
        var half = pads == null ? 5 : (pads == pit ? PIT_METRES/4 : 12);
        var back = gap + half;
        var front = gap - half;
        if (gap < -12 && advance > 0) {
            var limit = (68 + back) / (pads == pit ? 3.0 : 2.0) - 68;
            if (front < limit) { front = limit; }
        }
        if (stunt) { stuntMarker(dc, track, back, front, lane, pads); return; }
        var far = 68.0 / (68 + back);
        var near = 68.0 / (68 + front);
        var offset = lane * 193;
        var topX = roadX(far) + offset * far;
        var bottomX = roadX(near) + offset * near;
        var bank = roll;
        var slope = bank;
        var drop = roadRise + cameraLift;
        var topY = drop * far;
        var bottomY = drop * near;
        var width = (pads == null ? 409 : 386 * PAD_HALF_WIDTH) * near;
        var channel = track.channel;
        var y = horizon;
        if (channel == FORK) {
            var first = divide(track, back);
            var last = divide(track, front);
            var side = lane > 0 ? 94 : -94;
            topX += side*first*far;
            bottomX += side*last*near;
            if (lane > 0) { topY -= 64*first*far; bottomY -= 64*last*near; }
        } else if (channel == HALF_PIPE && lane.abs() > 0.34) {
            var lip = (lane.abs()*193 - 66) / 182;
            var farWall = bankAt(back);
            var nearWall = bankAt(front);
            topY -= lip*farWall*far;
            bottomY -= lip*nearWall*near;
            slope -= (lane > 0 ? 1 : -1) * (nearWall + farWall) / 364;
            y += (bank - slope) * width * 0.5;
        }
        var tile = strip(pads, far, near);
        var left = topX - width * 0.5;
        var rows = tile.getHeight();
        var sx = width / tile.getWidth();
        var shear = (bottomX - topX) / rows;
        var sy = (bottomY - topY) / rows;
        xf.setMatrix([sx, shear, left, sx*slope, sy + bank*shear, y + topY + bank*(left-233)]);
        dc.drawBitmap2(0, 0, tile, opts);
    }

    private function jumpHeight(t as Float) as Float {
        return t < 0 || t > 1 ? 0.0 : (48 + 2240 * t) * (1 - t);
    }

    private function tag(dc as Graphics.Dc, x as Float, y as Float, p as Float, health as Number, pursuit as Boolean, i as Number) as Void {
        var width = (20 + 32*p).toNumber();
        var at = x.toNumber() - width/2;
        var top = (y - 35*p - 10).toNumber();
        var key = pursuit ? -health-1 : health;
        var cached = lastHealth.indexOf(key);
        var bar = healthBars[cached >= 0 ? cached : i];
        if (cached < 0) {
            lastHealth[i] = key;
            var ink = bar.getDc();
            ink.setColor(0x060e26, Graphics.COLOR_TRANSPARENT);
            ink.fillRectangle(0, 0, 64, 9);
            ink.setColor(pursuit ? 0xffda5b : (health <= 56 ? 0xff4268 : 0x61ffdf), Graphics.COLOR_TRANSPARENT);
            ink.fillRectangle(2, 2, (health*60+99)/100, 5);
        }
        dc.drawScaledBitmap(at-2, top-2, width+4, 9, bar);
        if (pursuit) {
            dc.setColor(0xffda5b, Graphics.COLOR_TRANSPARENT);
            var c = x.toNumber();
            dc.fillPolygon([[c-7,top-11],[c+7,top-11],[c,top-3]]);
        }
    }

    private function racers(dc as Graphics.Dc, r as Race, track as Course, boundary as Float, beyond as Boolean, last as Number) as Void {
        var field = r.field;
        var order = field.order;
        var gaps = r.gaps;
        var lead = advance;
        var pilot = lead > 0;
        var nearest = pilot ? 6 : -24;
        var kind = r.kind;
        var cars = pilot ? low : rivals;
        var positions = r.lines;
        var h = horizon;
        var acrobat = stunt;
        var range = acrobat ? 162 : 390;
        var rise = roadRise;
        var leaping = track.launchGap < 10000;
        var channel = track.channel;
        var hit = r.damageMs > 250 ? r.hitRival : -1;
        var tilt = roll;
        var spiral = twist;
        var wall = tubeBlend > 0;
        var turn = pilot ? 0.0 : r.bend * 1.6;
        var pan = camera;
        var bendRate = curve;
        var floor = depthFloor;
        var matrix = xf;
        var options = opts;
        var echo = r.ghost;
        var pursuit = kind == REVENGE;
        var combat = kind == DEATH_RACE || pursuit;
        var blast = r.elapsed - field.blastAt;
        var first = kind == GHOST ? -1 : 0;
        if (blast >= 0 && blast < 510 && field.victim >= 0) { first = -2; }
        for (var n = last; n >= first; n--) {
            var i;
            var gap;
            var lane;
            if (n >= 0) {
                i = order[n];
                gap = gaps[i];
                if (gap < nearest) {
                    if (first == 0 && field.live == 31) { return; }
                    continue;
                }
                if (gap > range) { continue; }
                lane = positions[i];
            } else if (n == -1) {
                if (echo == null || echo.saved == null) { continue; }
                gap = echo.metres - r.distance;
                if (gap < -15 || gap > range) { continue; }
                lane = echo.line;
                i = 5;
            } else {
                gap = field.blastGap - blast * 0.024;
                if (gap < -35 || gap > range) { continue; }
                lane = field.blastLine;
                i = 6;
            }
            if ((gap >= boundary) != beyond) { continue; }
            if (lead > 0) {
                gap -= lead;
                if (gap < -62) { continue; }
            }
            var p;
            var wallHeight = 0.0;
            if (i == hit) {
                lane -= r.kick * (r.damageMs - 250) / 850;
                lane = lane > 0.94 ? 0.94 : (lane < -0.94 ? -0.94 : lane);
            }
            if (wall && gap >= tubeStart && gap < tubeLeft) {
                var angle = lane * 3.141593;
                var c = Math.cos(angle) as Float;
                var s = Math.sin(angle) as Float;
                p = 68.0 / (68 + gap);
                var bend = tubeBend * gap * (1 - p);
                var x = 233 + (RACER_RADIUS*s - camera)*p + bend;
                var y = h + (tubeRise + RACER_RADIUS*c)*p;
                if (i == 6) {
                    film.impact(dc, x, y, p, blast);
                } else {
                    var k = (i == 5 ? 1.9845 : 1.47) * p;
                    var cs = c*k;
                    var sn = s*k;
                    var yaw = pilot ? bearing((x-233)*c - (y-h)*s, tubeBend*gap*2*c) : 0.0;
                    var pose = pilot ? lowPose(yaw, (x-233)*s + (y-h)*c) : 0;
                    var vehicle = i == 5 ? pacer : cars[i][pose];
                    var side = vehicle.getWidth()/2;
                    if (yaw < 0) { side = -side; }
                    matrix.setMatrix([side < 0 ? -cs : cs, sn, x - cs*side - sn*16,
                        side < 0 ? sn : -sn, cs, y + sn*side - cs*16]);
                    dc.drawBitmap2(0, 0, vehicle, options);
                }
                continue;
            }
            var x;
            var y;
            var cs = 0.0;
            var sn = 0.0;
            if (spiral != 0 && gap > 0) {
                p = 68.0 / (68 + gap);
                var ahead = 1 - p;
                var sweep = ahead * (1 - 0.5 * p);
                var az = spiral * sweep;
                cs = p * (Math.cos(az) as Float);
                sn = p * (Math.sin(az) as Float) * bankScale;
                var lateral = lane * 193;
                x = 233 + bendRate + p * (helixSlope + p * helixBow) + lateral * cs;
                y = h + rise * p + tilt * (x - 233) + lateral * sn;
                sn = (sn + tilt * cs) * 1.47;
                cs *= 1.47;
            } else if (acrobat) {
                project(track, gap);
                p = scaleAt;
                x = px + lane * dx * 0.778226;
                y = py + lane * dy * 0.778226;
                if (y < -30) { continue; }
                cs = dx * 0.00592742;
                sn = dy * 0.00592742;
            } else {
                p = 68.0 / (68 + gap);
                x = 233 + (lane * 193 - pan) * p;
                if (p < 1) {
                    var off = 1 - p;
                    x += bendRate * off * off / (p < floor ? floor : p);
                }
                y = h + rise * p + tilt * (x - 233);
                if (leaping) {
                    var along = gap - track.launchGap;
                    var altitude = along < 0 && along > -68 ? 48*(1+along/68) : jumpHeight(along / track.jumpSpan);
                    y += (cameraLift - altitude) * p;
                } else if (channel == FORK) {
                    var split = divide(track, gap);
                    x += (lane > 0 ? 94 : -94) * split * p;
                    y += (cameraLift - (lane > 0 ? 64 * split : 0)) * p;
                } else if (channel == HALF_PIPE) {
                    var across = lane.abs() * 193 - 66;
                    if (across > 0) { wallHeight = bankAt(gap); }
                    y += (cameraLift - across * wallHeight / 182) * p;
                }
            }
            if (i == 6) { film.impact(dc, x, y-21*p, p, blast); continue; }
            var angle;
            var view;
            if (pilot) {
                if (p > 1 && (x < -58*p || x > 466+58*p || y < -50*p || y > 466+65*p)) { continue; }
                if (p < 1) {
                    var tangent = floor < 1 ? 2*bendRate*(1-p)/p : bendRate*(1-p*p);
                    view = bearing(x-233, tangent);
                } else {
                    view = Math.atan2(233-x, 466.0).toFloat() * (45/3.141593);
                }
                angle = lowPose(view, (rise-34.2647)*p);
            } else {
                view = (233 - x) * 0.006 + turn * (1 - p);
                angle = (view < 0 ? 0.5-view*2 : 0.5+view*2).toNumber();
                if (angle > 6) { angle = 6; }
            }
            var hull = i == 5 ? pacer : cars[i][angle];
            var centre = hull.getWidth()/2;
            if (acrobat) {
                var sign = view < 0 ? -1 : 1;
                var anchor = 39.3093;
                if (i == 5) { cs *= 1.35; sn *= 1.35; anchor = 33.2661; }
                var sx = sign*cs;
                var sy = sign*sn;
                matrix.setMatrix([sx, -sn, x - sx*centre + sn*anchor,
                    sy, cs, y - sy*centre - cs*anchor]);
            } else {
                var k = (i == 5 ? 1.9845 : 1.47) * p;
                var sx = view < 0 ? -k : k;
                var bank = pilot ? tilt : tilt + view * 0.035;
                if (wallHeight > 0) {
                    var face = lane > 0 ? 1 : -1;
                    var grade = wallHeight / 182;
                    var lift = 34.2647 * p / (Math.sqrt(1 + grade*grade) as Float);
                    bank -= face * wallHeight / 215;
                    x -= face*lift*grade;
                    y -= lift;
                } else { y -= 34.2647*p; }
                var left = x - sx * centre;
                var top = y - 16 * k + bank * (left - x);
                matrix.setMatrix([sx, 0.0, left, bank * sx, k, top]);
            }
            dc.drawBitmap2(0, 0, hull, options);
            if (combat && i < 5) {
                var health = field.health[i];
                if (pursuit ? field.pilots[i] == field.target : (gap < 96 && health < 100)) {
                    tag(dc, x, acrobat ? y-30*p : y, p, health, pursuit, i);
                }
            }
        }
    }

    private function player(dc as Graphics.Dc, r as Race, time as Number, boost as Float) as Void {
        var lane = r.line;
        var shape = r.course.stunt;
        var wall = shape == TUBE;
        var sliding = r.drift;
        var damage = r.damageMs;
        var scale = 0.68 - 0.06 * boost;
        var x = 233 + lane * 46;
        var y = 317 + roll * (x - 233) + 2 * (Math.sin(time * 0.009) as Float);
        if (damage > 600) { x += 7 * (Math.sin(time * 0.091) as Float); }
        var bank = r.bank;
        var lean = bank * 0.23 + roll;
        var attack = r.attack;
        var flight = shape == JUMP;

        if (bankRise > 0) {
            var u = (lane.abs() - 0.245) * 4.8;
            u = u < 0 ? 0.0 : (u > 1 ? 1.0 : u);
            var side = lane < 0 ? -u : u;
            y += u*(34.2647 - wallY) - roll*(x - 233);
            x -= side * wallX;
            lean -= side * bankRise * 0.0044;
        }
        if (attack == 1 || attack == -1) {
            x += attack * 33 * (Math.sin(0.009378 * r.attackMs) as Float);
            lean += attack * 0.45;
        } else if (sliding != 0) {
            lean += sliding * 0.12;
            x -= sliding * 13;
        }
        var weight = wall ? (tubeLeft < 56 ? tubeLeft / 56 : 1.0) : tubeBlend;
        if (weight > 0) {
            var angle = lane * 3.141593 * (wall ? 1.0 : TUBE_ENTRY_SCALE);
            lean += (-angle - lean) * weight;
        }
        var radialX = 0.0;
        var radialY = 1.0;
        if (lean != 0) {
            radialX = -(Math.sin(lean) as Float);
            radialY = (Math.cos(lean) as Float);
        }
        if (weight > 0) {
            x += (233 + 105 * radialX - x) * weight;
            y += (233 + 105 * radialY - y) * weight;
        } else if (!flight && attack != 2) {
            dc.drawScaledBitmap((x - 91 * scale).toNumber(), (y + 13 * scale).toNumber(),
                (182 * scale).toNumber(), (52 * scale).toNumber(), shadow);
        }
        if (flight) { y -= r.course.air * (92 + 42 * r.trim); }
        if (attack == 2) {
            var yaw = (630 - r.attackMs) * 0.57142857;
            film.spin(dc, time, x, y, scale, yaw > 180 ? yaw - 360 : yaw, lean, weight == 0 && !flight, car, spin);
            return;
        }
        var turn = r.mode == GRID ? 0.0 : bank * 7.5 + r.bend * 3.1;
        var pose = (turn < 0 ? 0.5-turn*3 : 0.5+turn*3).toNumber();
        if (pose > 18) { pose = 18; }
        var sign = turn < 0 ? -1 : 1;
        var c = radialY * scale;
        var s = -radialX * scale;
        var ca = sign*c;
        var sa = sign*s;
        var matrix = xf;
        var jets = opts;
        matrix.setMatrix([ca*1.5, -s*1.5, x-ca*93+s*37.5, sa*1.5, c*1.5, y-sa*93-c*37.5]);
        dc.drawBitmap2(0, 0, car[pose], jets);
        if (r.mode == GRID) { return; }
        var pedal = r.pedal;
        var width = (35 + boost * 18) * scale;
        var length = (51 + 70 * boost + (time / 16) % 13) * scale;
        if (pedal == BRAKING) {
            width *= 0.79;
            length *= 0.38;
        } else if (pedal == FULL_POWER && time < r.powerUntil + COUNTDOWN_MS) {
            length += 28;
        }
        var tail = -turn * 0.115 * length;
        if (sliding != 0) { tail -= r.velocity * 12 + sliding * 24; }
        var engines = mounts[pose];
        var plume = exhaust;
        if (pedal == BRAKING) {
            lit[:tintColor] = 0xff4261;
            jets = lit;
        } else if (r.repairMs > 0) {
            lit[:tintColor] = 0x66ff97;
            jets = lit;
            width *= 1.35;
        }
        for (var j = 3; j < 7; j += 2) {
            var dx = engines[j] * sign;
            var dy = engines[j + 1];
            var tx = x + c * dx - s * dy;
            var ty = y + s * dx + c * dy;
            if (weight > 0) {
                matrix.setMatrix([radialY*width/44, radialX*length/96, tx-radialY*width*0.5-radialX*length*0.15,
                    -radialX*width/44, radialY*length/96, ty+radialX*width*0.5-radialY*length*0.15]);
            } else {
                matrix.setMatrix([width / 44, tail / 96, tx - width * 0.5 - tail * 0.15,
                    0.0, length / 96, ty - length * 0.15]);
            }
            dc.drawBitmap2(0, 0, plume, jets);
        }
        if (sliding != 0 && (time / 58) % 3 != 2) {
            dc.drawBitmap(x.toNumber() + (sliding > 0 ? -12 : -96), y.toNumber() + 9, sparks);
        }
        if (damage > 420) {
            var onRight = r.hitRival >= 0 ? r.kick < 0 : lane > 0;
            dc.drawBitmap((x + (onRight ? -8 : -104)).toNumber(), y.toNumber(), sparks);
        }
    }

    function draw(dc as Graphics.Dc, r as Race, time as Number, nose as Boolean) as Void {
        var distance = r.distance;
        var laneAtCar = r.line;
        var bank = r.bank;
        var boostMs = r.boostMs;
        var boost = boostMs > 460 ? 1.0 : boostMs / 460.0;
        advance = nose ? bonnet.ADVANCE : 0.0;
        var track = nose ? bonnet.sample(r) : r.course;
        var shape = track.stunt;
        var wall = shape == TUBE;
        var turn = r.bend;
        curve = turn * 162;
        if (wall) {
            roll = 0.0;
            camera = 0.0;
        } else {
            var drift = r.drift;
            roll = turn * 0.12 + bank * (drift == 0 ? 0.045 : 0.14);
            if (nose) {
                camera = laneAtCar*193 + bank*15 + drift*23;
                roll += bank * 0.08 + drift*0.09;
                if (r.attackMs > 0) {
                    roll += r.attack == 2 ? 0.41*(Math.sin(r.attackMs*0.00997331) as Float) : 0.22*r.attack;
                }
            } else { camera = laneAtCar * 147 + (drift == 0 ? 0 : bank*42); }
        }
        var channel = track.channel;
        var launchGap = track.launchGap;
        var progress = (distance + advance) / 32;
        entry = track.entry;
        exit = track.exit;
        var segment = track.section;
        section = segment;
        stunt = r.mode == RACING && (shape == LOOP || (shape == CORKSCREW && track.phase > 0)) && r.course.stunt != JUMP;
        var fraction = progress - progress.toNumber();
        depth = 1.84 + fraction * 0.613333;
        var open = segment + STRIPS <= entry || segment > exit;
        cameraLift = 0.0;
        tubeBlend = 0.0;
        var approach = entry - segment - fraction;
        var cylinderRoad = track.tubeEnd > 0 && segment <= exit && approach < 18 && (!stunt || track.spin != 0);
        depthFloor = 1.0;
        if (cylinderRoad) {
            tubeStart = approach * 32;
            tubeLeft = (track.tubeEnd - segment - fraction) * 32;
        }
        if (wall && tubeLeft >= 192) {
            tubeBlend = 1.0;
            horizon = 207 + 12 * (Math.sin(progress * 0.3) as Float);
        } else {
            var sway = 16 * (Math.sin(distance * 0.006) as Float) - 11 * boost;
            horizon = nose ? PILOT_HORIZON + sway*0.60 : 133 + sway;
            if (track.pitch > 0) { horizon += 72 * (Math.sin(track.pitch * 0.5) as Float); }
            if (cylinderRoad) {
                var w = approach > 0 ? 1 - approach / 6 : tubeLeft / 192;
                if (w > 0) {
                    tubeBlend = w * w * (3 - 2 * w);
                    horizon += (207 + 12 * (Math.sin(progress * 0.3) as Float) - horizon) * tubeBlend;
                    roll *= 1 - tubeBlend;
                }
            }
        }
        if (cylinderRoad) {
            if (track.route == null && !r.longRun) {
                var start = circuit[segment];
                var change = circuit[segment+1] - start;
                tubeRate = change / (68.0 * 3 * 32);
                tubeBend = (start + change*fraction) / 68;
                if (tubeStart > 0) {
                    var arc = tubeBend * (68 + (tubeStart > 256 ? 256 : tubeStart));
                    if (stunt) { arc += (curve - arc) * (1 - track.phase) * 1.8; }
                    curve = arc;
                } else {
                    curve = tubeBend * 68;
                    depthFloor = 0.105;
                }
            } else {
                tubeRate = 0.0;
                tubeBend = curve / (68 + (tubeStart > 180 ? tubeStart : 180));
            }
            if (tubeBlend > 0) {
                var lane = r.course.stunt == TUBE ? laneAtCar : laneAtCar * TUBE_ENTRY_SCALE;
                var orbit = nose ? (WALL_RADIUS - PILOT_RISE) * tubeBlend : CHASE_ORBIT;
                if (!wall) { orbit *= tubeBlend; }
                camera = (wall ? 0.0 : camera * (1 - tubeBlend)) + orbit * (Math.sin(lane*3.141593) as Float);
                cameraLift = (nose ? 0.0 : WALL_LIFT * tubeBlend) + orbit * (1 - (Math.cos(lane*3.141593) as Float));
            } else if (nose && r.course.stunt == TUBE) {
                roll = 0.0;
                camera = 0.0;
            }
        } else if (!r.longRun && track.route == null) {
            var bends = circuit;
            var start = bends[segment];
            curve = start + (bends[segment + 1] - start) * fraction;
            depthFloor = 0.105;
            roll = bank * (nose ? 0.14 : 0.045);
        }
        twist = 0.0;
        frontRise = 0.0;
        frontShift = 0.0;
        if (stunt && shape == CORKSCREW) {
            var tilt = (Math.sin(track.phase * 3.141593) as Float);
            twist = track.hand * 1.25 * tilt;
            var under = 0.3 - track.hand * laneAtCar;
            if (under > 0) { twist *= 1 - TWIST_EASE * under; }
            bankScale = nose ? PILOT_RISE / 219 : 1.0;
            var unwind = 1 - tilt;
            var bend = curve * (depthFloor < 1 ? 4.5 : 1.0) * unwind * unwind;
            var reach = track.hand * (depthFloor < 1 ? 200 - 215 * tilt : 208) * tilt;
            if (nose) {
                var sweep = twist * (54 * 1.5 * 6.283185 / 1.25) / track.span;
                var pitch = -camera * sweep;
                frontRise = pitch < -20 ? -20.0 : (pitch > 41 ? 41.0 : pitch);
                frontShift = frontRise * sweep / 3;
            } else {
                roll += track.hand * 0.16 * tilt;
                horizon += (depthFloor < 1 ? (track.phase - 0.5) * 270 : -28) * tilt;
            }
            curve = bend + reach;
            helixSlope = -2 * bend - 1.5 * reach - camera;
            helixBow = bend + 0.5 * reach;
            depthFloor = 1.0;
        }
        if (cylinderRoad && tubeStart > 0) { tubeBend = curve / (tubeStart + 68); }
        if (!wall && r.course.launchGap < 68) {
            var actual = r.course;
            if (actual.stunt == JUMP) {
                cameraLift = jumpHeight(actual.phase) - actual.air * (92 - r.trim * 92);
                horizon += actual.air * (0.5 - actual.phase) * 105;
            } else if (actual.launchGap > 0) {
                cameraLift = 48 * (1 - actual.launchGap / 68);
            }
        }
        bankRise = 0.0;
        if (channel == FORK) {
            var split = divide(track, 0.0);
            var right = r.branch > 0 || (r.branch == 0 && laneAtCar > 0.17);
            camera += (right ? 94 : -94) * split;
            if (right) { cameraLift = 64 * split; }
        } else if (channel == HALF_PIPE) {
            bankStart = track.channelGap - 128;
            bankEnd = track.channelGap + track.channelMetres + 128;
            bankRamp = (track.channelMetres + 256)*0.19;
            bankRise = bankAt(0.0);
            var grade = bankRise/182;
            wallY = 34.2647 / (Math.sqrt(1 + grade*grade) as Float);
            wallX = wallY*grade;
            var up = laneAtCar.abs()*193-66;
            cameraLift = up > 0 ? up*bankRise/182 : 0.0;
            roll += laneAtCar * bankRise * 0.001;
        }
        roadRise = nose ? PILOT_RISE : 352 - horizon;
        if (cylinderRoad) { tubeRise = roadRise - WALL_RADIUS + cameraLift; }
        var bottom = 466;
        if ((stunt || (!cylinderRoad && channel == 0 && launchGap > 256)) && cameraLift == 0) {
            if (nose && camera.abs() < 48 && frontRise > -12 && roll.abs() < 0.38) {
                bottom = (horizon + 89 + 233*roll.abs()).toNumber();
            } else if (!nose && !stunt && camera.abs() < 30) {
                bottom = (horizon + 1.09*roadRise + 233*roll.abs()).toNumber();
            }
        }
        if (bottom < 466) { dc.setClip(0, 0, 466, bottom); }
        backdrop(dc, r, track, time, boost, fraction, cylinderRoad, bottom);
        if (bottom < 466) { dc.clearClip(); }
        if (stunt) { stuntRoad(dc, track); }
        else if (launchGap <= 256 || (launchGap < 10000 && cylinderRoad)) { jumpRoad(dc, track); }
        else if (cylinderRoad) { tubeRoad(dc, track); }
        else if (channel == FORK) { forkRoad(dc, track); }
        else if (channel == HALF_PIPE) { halfPipe(dc, fraction); }
        else if (open) { openRoad(dc); }
        else {
            var strips = exit - segment > 7 && depthFloor < 1 ? 8 : STRIPS;
            ribbon(dc, strips);
        }
        var parked = false;
        if (distance < 192 && channel == 0 && r.travelled == 0 && open && !stunt && launchGap > 196) {
            parked = r.mode == GRID && !nose;
            grid(dc, r, 68.0 - distance - advance, horizon, curve, parked);
        }
        var boundary = cylinderRoad && tubeLeft >= -22 ? tubeLeft + advance : 10000.0;
        var length = r.lapMetres;
        var finish = length - distance.toNumber() % length;
        if (finish >= length - 26) { finish -= length; }
        var index = r.nextPad;
        var at = 310 + index * PAD_SPACING;
        var gap = at - distance;
        var lane = r.padLane;
        var repair = r.pit;
        if (gap > PAD_SPACING - 35 && index > 0) {
            if (r.repairPad(index-1)) { gap = -1000.0; }
            else {
                lane = r.padLine(index-1);
                gap -= PAD_SPACING;
                repair = false;
            }
        } else if (at >= r.finishMetres && r.kind != DEATH_RACE && r.kind != ELIMINATOR) {
            gap = -1000.0;
        }
        var outside = boundary <= 224 + advance;
        var top = 4;
        var split = -1;
        var ordinary = outside && r.field.live == 31 && r.kind != GHOST;
        if (ordinary) {
            var gaps = r.gaps;
            var order = r.field.order;
            var nearest = nose ? 6 : -24;
            while (top >= 0 && gaps[order[top]] > 390) { top--; }
            if (top >= 0 && gaps[order[top]] < nearest) { top = -1; }
            split = top;
            while (split >= 0 && gaps[order[split]] >= boundary) { split--; }
            if (split >= 0 && gaps[order[split]] < nearest) { split = -1; }
        }
        do {
            if (finish < 460 && (finish >= boundary) == outside) { marker(dc, track, finish.toFloat(), 0.0, null); }
            if (gap >= -35) {
                if (!repair) {
                    if ((gap >= boundary) == outside) { marker(dc, track, gap, lane, accel); }
                } else {
                    if ((!nose || gap >= 12) && (gap - PIT_METRES/4 >= boundary) == outside) { marker(dc, track, gap - PIT_METRES/4, lane, pit); }
                    if (gap > (nose ? 68 : PIT_METRES/2 - 6) && (gap - PIT_METRES*3/4 >= boundary) == outside) {
                        marker(dc, track, gap - PIT_METRES*3/4, lane, pit);
                    }
                }
            }
            if (!parked && top > split) {
                racers(dc, r, track, boundary, outside, top);
            }
            if (!outside) { break; }
            cylinder(dc, r, track, fraction);
            if (ordinary) { top = split; split = -1; }
            outside = false;
        } while (true);
        if (boost > 0) {
            dc.drawScaledBitmap(-4, -((time / 10) % 12), 474, 482, wake);
        }
        if (nose) { bonnet.draw(dc, r, time, boost); }
        else { player(dc, r, time, boost); }
    }
}
