/* hero-vine.js — the live hero: the grapevine at dusk moves in the breeze and answers the pointer.

   main.css ("The art") paints the vine as a still picture, on every page and at once. After the page has loaded, this
   file takes the same vine apart — sky, garden lamps, leaves behind, bunches, leaves in front — and lets it live, on a
   <canvas> that covers the still picture without a jump:
     · a breath of wind wakes it; a breeze goes through the leaves; the bunches swing from their stalks; the garden lamps
       and the small lights in the leaves twinkle; a string of coloured lights comes on, one after the other; fireflies
       drift; now and then a golden leaf comes loose and sails down. All of it keeps clear of the words
       (on a phone the leaf sinks on behind them, faint)
     · the pointer (mouse, pen, finger) is a warm lantern: grapes and leaves near it light up, lamps grow brighter, fireflies
       come closer. A stroke pushes leaves and swings a bunch, every grape on its own; a click or tap sends a gust through
       the vine, which takes a leaf along; scrolling rocks it; for the keyboard the lantern hangs at what has the focus
     · a firefly carries that light: it circles round the pointer, or flies along the grapes while there is none
   The still picture stays, and nothing is loaded, with reduced motion (the system's, or "Reduce" in Reading & display),
   Data saver, high contrast, forced colours, and on a device without a graphics card that WebGL 2 can use. It comes back
   when the device turns out too slow. The vine rests while the hero is out of sight, the tab is hidden or something covers the
   page (a presentation, the booth's display, the raffle's big screen, a video that fills the screen), and some time after the
   last touch, key or scroll (REST_AFTER).

   The file runs in two places. On the page (part "The page") it finds out where the vine hangs and what the reader does;
   only main.css knows the first: --scene and --art-at, read from the canvas. Everything else — files, movement, drawing —
   runs in a worker of its own, from the same file, so that a slow phone's page scrolls and answers as if there were no
   vine at all. A browser that cannot draw from a worker (Safari before 17) does it on the page.
   The parts and the grapes' places: assets/img/hero/live-*.{avif,webp,json}, made by scripts/dev/hero_art/live.py.
   Tests: tests/test_r56_live.py, tests/browser/test_r56_live.py. <html data-vine="always"> (theirs) = also without a
   graphics card, and however slow. */
(function () {
  "use strict";
  var PAGE = typeof document !== "undefined";
  if (PAGE && window.GVHero) return;
  var SELF = PAGE ? (document.currentScript && document.currentScript.src) || "/assets/js/hero-vine.js" : self.location.href;
  var FILES = SELF.replace(/js\/[^/]*$/, "img/hero/");
  // the version of the live-* files: their address changes only when they do, not with every update of the site.
  // scripts/dev/hero_art/build.py writes it here
  var ART = "bb5e22be";

  function clamp(v, low, high) { return v < low ? low : v > high ? high : v; }
  function smooth(low, high, v) { var t = clamp((v - low) / (high - low), 0, 1); return t * t * (3 - 2 * t); }
  /* a slow, never repeating wave between about -1 and 1 */
  function wave(t) { return 0.55 * Math.sin(t) + 0.3 * Math.sin(t * 1.93 + 1.7) + 0.15 * Math.sin(t * 3.71 + 4.1); }
  /* how far v is out of a range: 0 in it */
  function beyond(v, low, high) { return Math.max(0, v - high) + Math.min(0, v - low); }
  function random(low, high) { return low + Math.random() * (high - low); }

  // ------------------------------------------------------------------------------------------------ the two scenes
  // shift: how far a part follows the pointer (px; near parts move more). Bunches hang from pivot, length px below it; wind:
  // how much more than the others the breeze swings one. string: the coloured lights go on to the left from `from`, one
  // every `gap` px, as many as `count`: far more than any screen shows. Their wire hangs in bows of four lights, `dip` px
  // deep; hangString() finds the height
  var SCENES = {
    wide: {
      width: 1880, sway: 1, lattice: 58, light: [600, 250, 250, 120], fireflies: 34, reach: 1,
      bunches: {
        second: { pivot: [792, 34], length: 262, shift: 1, slow: 1.12 },
        main: { pivot: [576, 58], length: 360, shift: 3, slow: 1 },
        third: { pivot: [1456, 20], length: 410, shift: 7, slow: 0.94 },
        fourth: { pivot: [1750, 24], length: 365, shift: 6, slow: 1.05 }
      },
      leaves: { back: { shift: 2.5, power: 0.8 }, front: { shift: 4, power: 1 } },
      order: ["second", "back", "main", "front", "third", "fourth"],
      // the small lights in the leaves: x, y, colour (HUES)
      sparks: [[640, 128, 0], [704, 176, 1], [772, 150, 2], [842, 178, 0], [914, 146, 3], [986, 196, 0], [1060, 142, 4], [1126, 158, 1],
        [1206, 138, 0], [1282, 176, 2], [1360, 162, 0], [1428, 128, 3], [1600, 150, 0], [1668, 176, 1], [1836, 150, 4]],
      string: { from: 262, gap: 84, count: 26, r: [6, 11], y: 392, dip: 30, lines: ["lamps"] },      // the garden lamps go on
      // a leaf comes loose at one of these places: x, y, 1 = in front of the main bunch (between the grapes it would be cut
      // into yellow splinters). At the others the leaves in front hide it whole: it slips out from under them
      falls: [[652, 128, 1], [706, 142, 1], [850, 118, 0], [1070, 122, 0], [1275, 124, 0], [1365, 130, 0], [1595, 138, 0]],
      // how large it is, seconds until the next, until the first; dim: how much of it is seen behind words (0: it is gone before)
      leaf: { size: [0.6, 0.76], every: [16, 30], first: [5, 8], dim: 0 }
    },
    phone: {
      width: 520, sway: 0.7, lattice: 36, light: [440, 235, 60, 70], fireflies: 22, reach: 0.62,
      bunches: { main: { pivot: [433, 96], length: 226, shift: 2, slow: 1, wind: 1.7 } },
      leaves: { back: { shift: 1.5, power: 0.8 }, front: { shift: 2.5, power: 1 } },
      order: ["back", "main", "front"],
      sparks: [[504, 172, 0], [396, 142, 1]],                              // the menu's buttons stand on the others
      string: { from: 352, gap: 42, count: 60, r: [1.8, 3.6], dip: 12, lines: ["top", "low"] },      // under the menu, and over the panel below
      falls: [[436, 150, 1], [460, 152, 1], [398, 140, 1]],
      leaf: { size: [0.4, 0.5], every: [8, 15], first: [2.5, 4.5], dim: 0.3 }
    }
  };
  // honey, rose, lavender, evening blue, mint: the colours of the site's first lights in the vines, in a softer key (linear light)
  var HUES = [[1, 0.52, 0.12], [1, 0.30, 0.30], [0.55, 0.34, 1], [0.24, 0.55, 1], [0.30, 0.90, 0.55]];
  var GOLD = [1.5, 0.6, 0.075];                                              // the lantern's shine: a paler light looks like grey haze on the blue
  var ROW = [2, 0, 4, 1, 0, 3, 2, 0, 1, 0, 4];                               // the colours along the string

  // ------------------------------------------------------------------------------------------------ what the graphics card runs
  var PLACE = "uniform vec4 u_place; uniform vec2 u_size; vec4 at(vec2 p) { vec2 c = (u_place.xy + p * u_place.z) / u_size; return vec4(c.x * 2. - 1., 1. - c.y * 2., 0., 1.); }\n";
  var NOISE = "float grain() { return fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) / 255. - .5 / 255.; }\n";
  var SHADERS = {
    part: ["in vec2 a_at, a_uv, a_move; uniform vec2 u_sheet, u_shift; out vec2 v_at, v_uv;\n" + PLACE +
      "void main() { v_at = a_at + a_move + u_shift; v_uv = a_uv / u_sheet; gl_Position = at(v_at); }",
      "in vec2 v_at, v_uv; uniform sampler2D u_tex; uniform vec4 u_lamp, u_answer; uniform vec2 u_menu; uniform float u_seen; out vec4 colour;\n" + NOISE +
      "void main() { vec4 t = texture(u_tex, v_uv); vec2 d = v_at - u_lamp.xy; float near = u_lamp.z / (1. + dot(d, d) / u_lamp.w) * smoothstep(u_menu.x, u_menu.y, v_at.y);\n" +
      // u_menu: from the middle of the menu to a little below it; no more light on the leaves behind its words than in the still picture.
      // u_answer: how much a lamp lights this part, shines through it (leaves glow yellow-green), its own strength, grain
      "vec3 c = t.rgb * u_answer.z, room = max(vec3(t.a) * vec3(.93, .90, .80) - c, 1e-4);\n" +
      "vec3 more = t.rgb * near * (u_answer.x + vec3(1.5, 1.15, .18) * u_answer.y); c += room * (1. - exp(-more / room));\n" +
      "colour = vec4(c + grain() * u_answer.w * t.a, t.a) * u_seen; }"],
    grape: ["in vec2 a_corner; in vec4 a_grape, a_skin; in vec2 a_move; uniform vec2 u_sheet, u_shift; uniform vec4 u_from; uniform float u_scale; out vec2 v_q, v_uv, v_own, v_at; out float v_shade;\n" + PLACE +
      "void main() { v_q = a_corner * 1.12; v_shade = a_skin.w; v_at = a_grape.xy + v_q * a_grape.w + a_move + u_shift;\n" +
      "v_uv = (u_from.xy + (a_skin.xy + v_q * a_skin.z - u_from.zw) * u_scale) / u_sheet; v_own = (u_from.xy + (a_grape.xy + v_q * a_grape.w - u_from.zw) * u_scale) / u_sheet; gl_Position = at(v_at); }",
      "in vec2 v_q, v_uv, v_own, v_at; in float v_shade; uniform sampler2D u_tex; uniform vec4 u_lamp; uniform vec2 u_menu; uniform float u_turned; out vec4 colour;\n" +
      "void main() { float r = length(v_q); \n" +
      // at rest its own place in the picture; turned out of its hiding place it shows the skin that it borrowed (live.py)
      "vec4 t = mix(texture(u_tex, v_own), texture(u_tex, v_uv) * vec4(vec3(v_shade), 1.), u_turned) * smoothstep(1.12, 1.0, r); if (t.a < .004) discard;\n" +
      "vec3 n = vec3(v_q, sqrt(max(1. - r * r, .0))); vec2 d = u_lamp.xy - v_at; float near = u_lamp.z / (1. + dot(d, d) / u_lamp.w) * smoothstep(u_menu.x, u_menu.y, v_at.y);\n" +
      "vec3 l = normalize(vec3(d, sqrt(u_lamp.w) * .62)), h = normalize(l + vec3(0., 0., 1.));\n" +
      "float lit = max(dot(n, l), 0.), deep = smoothstep(.02, .24, max(t.r, max(t.g, t.b)) / max(t.a, .01));\n" +
      "float shine = pow(max(dot(n, h), 0.), 70.) * .8 + pow(max(dot(n, h), 0.), 14.) * .16;\n" +
      "float rim = pow(1. - n.z, 2.2) * max(dot(normalize(v_q + 1e-4), normalize(d + 1e-4)), 0.);\n" +
      "vec3 c = t.rgb * (1. + near * (1.75 * lit + .15)) + t.a * deep * near * (vec3(1., .74, .44) * (shine + .55 * rim) + vec3(.36, .05, .17) * .3 * lit);\n" +
      "colour = vec4(min(c, vec3(t.a)), t.a); }"],
    glow: ["in vec2 a_corner; in vec4 a_spot; in vec4 a_hue; out vec2 v_q; out vec4 v_hue; out float v_kind;\n" + PLACE +
      "void main() { v_q = a_corner * 8.; v_hue = a_hue; v_kind = a_spot.w; gl_Position = at(a_spot.xy + a_corner * a_spot.z * 8.); }",
      "in vec2 v_q; in vec4 v_hue; in float v_kind; out vec4 colour;\n" + NOISE +
      "void main() { float d = length(v_q), core = exp(-d * d / .3), disc = 1. - smoothstep(.45, 1.35, d); vec3 white = vec3(1., .93, .8);\n" +
      // kind 0: a lamp far out of focus (its disc hides what is behind it); 1: a small sharp light; 2: only shine in the air.
      // Light adds up in linear values; the canvas holds sRGB ones. So: what the sum over a usual dusk sky would be, less that sky
      "vec3 light; float hides = 0.; vec3 sky = v_kind < .5 ? vec3(.002, .10, .33) : vec3(.004, .035, .11);\n" +
      "if (v_kind < .5) { light = (disc * .24 + core * .74) * mix(v_hue.rgb, white, core * .35) + (.055 * exp(-d * d / 3.6) + .007 * exp(-d * d / 17.6)) * v_hue.rgb; hides = disc * min(.85, .8 * v_hue.a); }\n" +
      "else if (v_kind < 1.5) light = exp(-d * d / .6) * mix(v_hue.rgb, white, .45) * 1.5 + (.11 * exp(-d * d / 3.5) + .02 * exp(-d * d / 16.)) * v_hue.rgb;\n" +
      "else light = (.05 * exp(-d * d / 2.6) + .012 * exp(-d * d / 12.)) * v_hue.rgb;\n" +
      "light *= 1.18 * v_hue.a * smoothstep(8., 5., d); light *= (1. + light / 5.) / (1. + light);\n" +
      "vec3 c = pow(sky * (1. - hides) + light, vec3(.4545)) - pow(sky, vec3(.4545)) * (1. - hides);\n" +
      "colour = vec4(max(c + grain() * step(.002, c), 0.), hides); }"],
    // the wire of the string lights: x, y, side (-1, 1), how much of it is seen
    wire: ["in vec4 a_wire; out float v_side, v_free;\n" + PLACE + "void main() { v_side = a_wire.z; v_free = a_wire.w; gl_Position = at(a_wire.xy); }",
      "in float v_side, v_free; uniform float u_shown; out vec4 colour; void main() { float a = .42 * u_shown * v_free * (1. - smoothstep(.35, 1., abs(v_side))); colour = vec4(vec3(.79, .64, .48) * a, a); }"]
  };

  function program(gl, name) {
    var p = gl.createProgram(), head = "#version 300 es\nprecision highp float;\n";
    [gl.VERTEX_SHADER, gl.FRAGMENT_SHADER].forEach(function (type, i) {
      var s = gl.createShader(type);
      gl.shaderSource(s, head + SHADERS[name][i]);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(name + ": " + gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    });
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(name + ": " + gl.getProgramInfoLog(p));
    var u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) || 0;
    for (var i = 0; i < n; i++) { var info = gl.getActiveUniform(p, i); u[info.name] = gl.getUniformLocation(p, info.name); }
    return { id: p, u: u, a: function (attribute) { return gl.getAttribLocation(p, attribute); } };
  }

  // ------------------------------------------------------------------------------------------------ files
  /* a picture of a blob, ready for the graphics card: [picture, are its colours multiplied by its alpha already?] */
  function picture(blob) {
    return createImageBitmap(blob, { premultiplyAlpha: "premultiply", colorSpaceConversion: "none" }).then(function (b) { return [b, true]; })
      .catch(function (e) {
        if (!PAGE) throw e;
        return new Promise(function (done, fail) {                           // browsers that do not know those options
          var img = new Image(), url = URL.createObjectURL(blob);
          img.onload = function () { URL.revokeObjectURL(url); done([img, false]); };
          img.onerror = function () { URL.revokeObjectURL(url); fail(e); };
          img.src = url;
        });
      });
  }
  /* the sheet with the parts of a scene (AVIF, or WebP where that fails), and where everything is on it */
  function files(scene) {
    function get(type) {
      return fetch(FILES + "live-" + scene + "." + type + "?v=" + ART).then(function (r) {
        if (!r.ok) throw new Error("live-" + scene + "." + type + ": " + r.status);
        return type === "json" ? r.json() : r.blob();
      });
    }
    return Promise.all([get("avif").then(picture).catch(function () { return get("webp").then(picture); }), get("json")]);
  }

  // ------------------------------------------------------------------------------------------------ one scene, alive
  function Vine(gl, name, image, data, again) {
    var set = SCENES[name], S = set.sway;
    var P = { part: program(gl, "part"), grape: program(gl, "grape"), glow: program(gl, "glow"), wire: program(gl, "wire") };
    var size = [1, 1], place = [0, 0, 1], words = [], cards = [], floor = 0, menu = 64;            // the hero in px; the picture's corner and scale in it; boxes in it; where the panel over its lower edge begins, where the menu ends
    var time = 0, woken = false, breeze = 0, breath = 1, waves = [];                       // breeze goes to breath: 1, or 0 when the vine shall rest
    var lamp = { x: set.light[0], y: set.light[1], power: 0, on: 0 };       // the light that the pointer or a firefly carries
    var pointer = { x: 0, y: 0, vx: 0, vy: 0, inside: false, seen: -1e9, lean: 0 };
    var falling = [], due = random(set.leaf.first[0], set.leaf.first[1]);                                   // the leaves in the air; seconds until the next comes loose
    var dim = set.leaf.dim;
    var haste = again ? 0.3 : 1;                                            // a reader who comes from another page of the site need not wait for the lights once more

    var texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, !image[1]);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image[0]);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    if (image[0].close) image[0].close();

    function buffer(values, use) { var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, values, use || gl.STATIC_DRAW); return b; }
    function attribute(p, attr, n, stride, offset, each) {
      var i = p.a(attr);
      if (i < 0) return;
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, n, gl.FLOAT, false, stride * 4, offset * 4);
      if (each) gl.vertexAttribDivisor(i, 1);
    }

    /* a part of the picture as a net of points that can move */
    function net(part, step) {
      var b = data.parts[part], nx = Math.max(1, Math.round(b[6] / step)), ny = Math.max(1, Math.round(b[7] / step));
      var rest = [], index = [], x, y;
      for (y = 0; y <= ny; y++) for (x = 0; x <= nx; x++) {
        rest.push(b[4] + b[6] * x / nx, b[5] + b[7] * y / ny, b[0] + b[2] * x / nx, b[1] + b[3] * y / ny);
        if (x < nx && y < ny) { var i = y * (nx + 1) + x; index.push(i, i + 1, i + nx + 1, i + 1, i + nx + 2, i + nx + 1); }
      }
      var n = rest.length / 4, m = { name: part, n: n, nx: nx, ny: ny, rest: rest, move: new Float32Array(n * 2), count: index.length, vao: gl.createVertexArray() };
      gl.bindVertexArray(m.vao);
      buffer(new Float32Array(rest));
      attribute(P.part, "a_at", 2, 4, 0); attribute(P.part, "a_uv", 2, 4, 2);
      m.moves = buffer(m.move, gl.DYNAMIC_DRAW);
      attribute(P.part, "a_move", 2, 2, 0);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(index), gl.STATIC_DRAW);
      gl.bindVertexArray(null);
      return m;
    }

    var parts = { sky: net("sky", 1e6) };
    // ---- leaves: every point of the net is a small spring that the breeze and the pointer pull at. None at the cane.
    Object.keys(set.leaves).forEach(function (part) {
      var m = parts[part] = net(part, set.lattice), low = data.parts[part][7];
      m.leaf = set.leaves[part];
      m.speed = new Float32Array(m.n * 2);
      m.loose = new Float32Array(m.n);
      m.stiff = new Float32Array(m.n);
      for (var i = 0; i < m.n; i++) { m.loose[i] = smooth(0.06, 0.95, m.rest[i * 4 + 1] / low); m.stiff[i] = random(0.85, 1.2); }
    });
    // ---- bunches: each swings from its stalk, turns round it, and lags behind at the tip
    var bunches = Object.keys(set.bunches).map(function (part) {
      var b = Object.assign({ name: part, swing: 0, swingV: 0, turn: 0, turnV: 0, bend: 0, bendV: 0, lift: 0, liftV: 0, phase: random(0, 60) }, set.bunches[part]);
      var m = parts[part] = net(part, set.lattice);
      m.bunch = b;
      return b;
    });
    var main = parts.main.bunch;
    // ---- the grapes of the main bunch, far ones first
    var grapes = data.grapes, G = grapes.length, box = data.parts.main, over = data.over;
    var grapeMove = new Float32Array((G + over.length) * 2), own = new Float32Array(G * 4), grapeLoose = grapes.map(function () { return random(0.8, 1.25); });
    var corners = buffer(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]));
    var grapeVao = gl.createVertexArray();
    gl.bindVertexArray(grapeVao);
    gl.bindBuffer(gl.ARRAY_BUFFER, corners); attribute(P.grape, "a_corner", 2, 2, 0);
    var grapeData = buffer(new Float32Array([].concat.apply([], grapes.concat(over.map(function (i) { return grapes[i]; }))))); attribute(P.grape, "a_grape", 4, 8, 0, true); attribute(P.grape, "a_skin", 4, 8, 4, true);
    var grapeMoves = buffer(grapeMove, gl.DYNAMIC_DRAW); attribute(P.grape, "a_move", 2, 2, 0, true);
    if (over.length) {                                                       // the same, from the grapes that are drawn a second time
      var overVao = gl.createVertexArray();
      gl.bindVertexArray(overVao);
      gl.bindBuffer(gl.ARRAY_BUFFER, corners); attribute(P.grape, "a_corner", 2, 2, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, grapeData); attribute(P.grape, "a_grape", 4, 8, G * 8, true); attribute(P.grape, "a_skin", 4, 8, G * 8 + 4, true);
      gl.bindBuffer(gl.ARRAY_BUFFER, grapeMoves); attribute(P.grape, "a_move", 2, 2, G * 2, true);
    }

    // ---- lights: garden lamps far behind, small lights in the leaves, fireflies, the lantern's shine
    var lamps = (data.lamps || []).map(function (l) { return { x: l[0], y: l[1], r: l[2], power: l[3], phase: random(0, 90), glow: 0 }; });
    var sparks = set.sparks.map(function (s) { return { x: s[0], y: s[1], hue: HUES[s[2]], phase: random(0, 90), glow: 0, tempo: random(0.6, 1.3) }; });
    var string = [], flies = [];
    set.string.lines.forEach(function (line, n) {
      for (var i = 0; i < set.string.count; i++) string.push({ line: line, x: set.string.from + set.string.gap * (n * 0.4 - i + random(-0.12, 0.12)), y: 0, r: random(set.string.r[0], set.string.r[1]), power: random(0.75, 0.95),
        hue: HUES[ROW[(i + n * 4) % ROW.length]], phase: random(0, 90), tempo: random(0.7, 1.7), late: 0.5 + i * 0.13 * haste, glow: 0, free: 0 });
    });
    var lights = lamps.concat(sparks, string);
    for (var f = 0; f < set.fireflies; f++) flies.push({ x: -1e4, y: 0, vx: 0, vy: 0, phase: random(0, 90), tempo: random(0.5, 1.2), r: Math.random() < 0.3 ? random(2.6, 3.6) : random(1.4, 2.3), hue: HUES[[0, 2, 0, 1, 0, 4, 0, 3][f % 8]], flash: 0, near: 0, clear: 0, hidden: 0, tap: 0 });
    var SPOTS = lamps.length + sparks.length + string.length + flies.length + 4, spots = new Float32Array(SPOTS * 8);
    var glowVao = gl.createVertexArray();
    gl.bindVertexArray(glowVao);
    gl.bindBuffer(gl.ARRAY_BUFFER, corners); attribute(P.glow, "a_corner", 2, 2, 0);
    var spotBuffer = buffer(spots, gl.DYNAMIC_DRAW);
    var spotAt = P.glow.a("a_spot"), hueAt = P.glow.a("a_hue");
    [spotAt, hueAt].forEach(function (i) { gl.enableVertexAttribArray(i); gl.vertexAttribDivisor(i, 1); });
    var wires = [], wireVao = gl.createVertexArray();                       // wires: [first, how many] points of each line
    gl.bindVertexArray(wireVao);
    var wireBuffer = buffer(new Float32Array(4), gl.DYNAMIC_DRAW); attribute(P.wire, "a_wire", 4, 4, 0);
    var leafVao = gl.createVertexArray();                                   // one half of a falling leaf: x, y, u, v of its corners
    gl.bindVertexArray(leafVao);
    var leafBuffer = buffer(new Float32Array(16), gl.DYNAMIC_DRAW); attribute(P.part, "a_at", 2, 4, 0); attribute(P.part, "a_uv", 2, 4, 2);
    gl.bindVertexArray(null);

    /* how far a point is from the nearest word, button or the menu, or from the nearest of other boxes, in px of the hero */
    function room(x, y, boxes) {
      var d = 1e9;
      boxes = boxes || words;
      for (var i = 0; i < boxes.length; i++) {
        var b = boxes[i], ex = Math.max(b[0] - x, 0, x - b[2]), ey = Math.max(b[1] - y, 0, y - b[3]);
        d = Math.min(d, ex * ex + ey * ey);
      }
      return Math.sqrt(d);
    }
    /* where the wire hangs, and which of its lights are lit (free: 0 to 1): none at a word, none under the panel.
       "lamps": it goes on from the garden lamps, lower where the words end lower; "top": between the menu and the first
       word; "low": between the last word and the panel. In every bow the lights hang from the wire, the ends highest.
       The wire is there only where lights are lit. Where the strip is too low for the largest of them, or fewer than three
       lights or eight in ten find room, there is nothing: a bare wire or a string in pieces looks like a scratch */
    function hangString() {
      var k = place[2], first = 1e9, end = 0, bow = set.string.gap * 4, up = set.string.r[1] * 0.8, half = 1.1 / k, points = [];
      words.forEach(function (b, i) { if (i) { first = Math.min(first, b[1]); end = Math.max(end, b[3]); } });     // the first is the menu
      function height(line, n, x) {                                          // of the lights, in px of the hero; x in the picture
        var f = (set.string.from + set.string.gap * n * 0.4 - x) / bow, dip = set.string.dip * k, y;
        f = 2 * (f - Math.floor(f)) - 1; f = 1 - f * f;                      // 0 at a bow's ends, 1 in its middle
        if (line === "top") return menu + (first - menu) * 0.42 + (f - 0.4) * Math.min(dip * 0.58, (first - menu) * 0.3);
        if (line === "low") return (end + floor) / 2 + (f - 0.4) * Math.min(dip, (floor - end) * 0.28);
        y = place[1] + set.string.y * k;
        y += Math.max(0, end + Math.min(48, (floor - end) / 2) - y) * smooth(340, 200, x);
        return y + (f - 0.4) * dip * clamp((floor - end) / 90, 0, 1);
      }
      string.forEach(function (l) {
        var y = height(l.line, set.string.lines.indexOf(l.line), l.x), r = l.r * k;
        l.y = (y - place[1]) / k;
        l.free = y + r * 1.4 < floor && (l.line !== "lamps" || floor - end > 48 * k) ? smooth(2 + r * 0.7, 6 + r * 1.3, room(place[0] + l.x * k, y)) : 0;
      });
      set.string.lines.forEach(function (line) {
        var all = string.filter(function (l) { return l.line === line; }), there = all.filter(function (l) { return l.x * k + place[0] > 0; });
        if (there.filter(function (l) { return l.free > 0.5; }).length < Math.max(3, there.length * 0.8)) all.forEach(function (l) { l.free = 0; });
      });
      wires = set.string.lines.map(function (line, n) {
        var from = points.length / 4;
        for (var start = set.string.from + set.string.gap * n * 0.4, x = start; x * k + place[0] > -20; x -= 8 / k) {
          var y = height(line, n, x) - up * k, Y = (y - place[1]) / k, seen = y + up * k < floor ? smooth(2, 8, room(place[0] + x * k, y)) : 0;
          seen *= smooth(0, bow * 0.7, start - x) * string.reduce(function (most, l) {      // its near end is lost in the dusk
            return l.line === line ? Math.max(most, l.free * smooth(1.5, 0.7, Math.abs(l.x - x) / set.string.gap)) : most;
          }, 0);
          points.push(x, Y - half, -1, seen, x, Y + half, 1, seen);
        }
        return [from, points.length / 4 - from];
      });
      gl.bindBuffer(gl.ARRAY_BUFFER, wireBuffer); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(points), gl.DYNAMIC_DRAW);
    }

    // ------------------------------------------------------------------ movement
    /* where a point of a bunch has moved to; z = how far it stands out in front of (-) or behind the stalk */
    function hang(b, x, y, z, out, i, slim) {
      var X = x - b.pivot[0], L = y - b.pivot[1], s = clamp(L / b.length, 0, 1.2), a = b.swing + b.bend * s, c = Math.cos(a), n = Math.sin(a);
      X = X * Math.cos(b.turn) * (slim || 1) - z * Math.sin(b.turn);
      out[i] = b.pivot[0] + X * c + L * n - x;
      out[i + 1] = b.pivot[1] - X * n + L * c - y + b.lift * s;
    }

    /* the push of the gusts whose front passes here in this step, into gust[0], gust[1]; false = none */
    var gust = [0, 0];
    function gustAt(x, y) {
      var hit = false;
      for (var i = 0; i < waves.length; i++) {
        var w = waves[i], dx = x - w.x, dy = y - w.y, d = Math.sqrt(dx * dx + dy * dy) || 1;
        if (d < w.was || d >= w.r) continue;
        var p = w.power * (w.even ? 1 : Math.exp(-d / (620 * set.reach))) / d;
        if (!hit) gust[0] = gust[1] = 0;
        gust[0] += dx * p; gust[1] += dy * p; hit = true;
      }
      return hit;
    }

    function step(dt) {
      time += dt;
      var t = time, calm = breeze, k0 = place[2], i, w;
      breeze += (breath - breeze) * (1 - Math.exp(-dt / (breath ? 0.7 : 1.6)));      // it starts from the still picture
      if (!woken && t > 0.35) { woken = true; waves.push({ x: (size[0] - place[0]) / place[2] + 40, y: -60, r: 0, was: 0, power: again ? 0.2 : 0.38, even: true }); }      // the wind that wakes it, from the right
      var gustiness = 0.55 + 0.45 * wave(t * 0.33) + 0.9 * Math.pow(Math.max(0, Math.sin(t * 0.47 + Math.sin(t * 0.13) * 2)), 6);
      for (w = waves.length - 1; w >= 0; w--) { waves[w].was = waves[w].r; waves[w].r += 1150 * set.reach * dt; if (waves[w].r > 2600 * set.reach) waves.splice(w, 1); }

      // the light: it follows the pointer; without one a firefly carries it along the grapes
      var here = pointer.inside && t - pointer.seen < 6, tx = pointer.x, ty = pointer.y;
      if (!here) { tx = set.light[0] + set.light[2] * wave(t * 0.42); ty = set.light[1] + set.light[3] * wave(t * 0.57 + 9); }
      var follow = 1 - Math.exp(-dt / (here ? 0.07 : 0.9));
      lamp.x += (tx - lamp.x) * follow; lamp.y += (ty - lamp.y) * follow;
      lamp.on += ((here ? 1 : 0) - lamp.on) * (1 - Math.exp(-dt / 0.35));
      lamp.power += ((here ? 1 : 0.62) * (1 + 0.06 * wave(t * 5)) - lamp.power) * (1 - Math.exp(-dt / 0.5));
      pointer.lean += ((here ? clamp((pointer.x * place[2] + place[0]) / size[0] * 2 - 1, -1, 1) : 0.35 * wave(t * 0.21)) - pointer.lean) * (1 - Math.exp(-dt / 0.5));
      var push = Math.sqrt(pointer.vx * pointer.vx + pointer.vy * pointer.vy);

      // leaves
      ["back", "front"].forEach(function (part, k) {
        var m = parts[part], amp = 9 * S * m.leaf.power * calm * gustiness, reach = 105 * set.reach, X, Y, L, j;
        for (i = 0; i < m.n; i++) {
          L = m.loose[i]; j = i * 2;
          if (!L) continue;
          X = m.rest[i * 4]; Y = m.rest[i * 4 + 1];
          var ph = X * 0.006 / set.reach - t * 1.25 + k * 2.4 + Y * 0.004;
          var wantX = amp * L * (0.35 + wave(ph * 1.7)), wantY = amp * 0.5 * L * wave(ph * 2.3 + 5);
          var ax = (wantX - m.move[j]) * 62 * m.stiff[i], ay = (wantY - m.move[j + 1]) * 74 * m.stiff[i];
          if (push > 1) {
            var dx = X + m.move[j] - pointer.x, dy = Y + m.move[j + 1] - pointer.y, near = Math.exp(-(dx * dx + dy * dy) / (reach * reach * 0.5));
            ax += pointer.vx * near * L * 5.5; ay += pointer.vy * near * L * 4;
          }
          if (gustAt(X, Y)) { m.speed[j] += gust[0] * L * 230 * S; m.speed[j + 1] += gust[1] * L * 150 * S; }
          var drag = Math.exp(-dt * 3.4);
          m.speed[j] = (m.speed[j] + ax * dt) * drag; m.speed[j + 1] = (m.speed[j + 1] + ay * dt) * drag;
          m.move[j] = clamp(m.move[j] + m.speed[j] * dt, -34 * S, 34 * S); m.move[j + 1] = clamp(m.move[j + 1] + m.speed[j + 1] * dt, -20 * S, 24 * S);
        }
      });

      // bunches
      bunches.forEach(function (b) {
        var middle = b.length * 0.55, x = b.pivot[0] + b.swing * middle, y = b.pivot[1] + middle, half = b.length * 0.36;
        var wind = calm * gustiness * (0.022 * wave(t * 0.9 * b.slow + b.phase) + 0.008), sway = wind * (b.wind || 1);
        var k = 11.5 * b.slow, reach = (pointer.x - x) / half, down = clamp((pointer.y - b.pivot[1]) / b.length, 0, 1);
        var touch = push > 1 && pointer.y > b.pivot[1] && pointer.y < b.pivot[1] + b.length * 1.1 ? Math.exp(-reach * reach * 1.4) : 0;
        var force = clamp(pointer.vx, -1400, 1400) * touch * down * 0.0036 / set.reach;
        var turn = clamp(pointer.vx, -1400, 1400) * touch * 0.0065 / set.reach;
        if (gustAt(b.pivot[0], y)) { b.swingV += gust[0] * 0.62; b.turnV += gust[0] * 0.5; b.liftV -= Math.sqrt(gust[0] * gust[0] + gust[1] * gust[1]) * 60 * S; }
        b.swingV += ((sway - b.swing) * k + force) * dt; b.swingV *= Math.exp(-dt * 0.75);
        b.turnV += ((wind * 5 + pointer.lean * 0.05 - b.turn) * 7 * b.slow + turn) * dt; b.turnV *= Math.exp(-dt * 0.9);
        // far out something softly holds it back: a bunch that hits a stop looks as if the picture hung
        b.swingV -= beyond(b.swing, -0.07, 0.09) * 260 * dt; b.turnV -= beyond(b.turn, -0.09, 0.09) * 150 * dt;
        b.bendV += ((-b.swingV * 0.05 - b.bend) * 46) * dt; b.bendV *= Math.exp(-dt * 2.2);
        b.liftV += (-b.lift * 90) * dt; b.liftV *= Math.exp(-dt * 3);
        b.swing = clamp(b.swing + b.swingV * dt, -0.14, 0.16); b.turn = clamp(b.turn + b.turnV * dt, -0.2, 0.2);
        b.bend = clamp(b.bend + b.bendV * dt, -0.06, 0.06); b.lift = clamp(b.lift + b.liftV * dt, -6, 6);
        var m = parts[b.name];
        var slim = b === main ? 1 - Math.min(0.12, Math.abs(b.turn) * 0.7) : 1;
        for (i = 0; i < m.n; i++) hang(b, m.rest[i * 4], m.rest[i * 4 + 1], 0, m.move, i * 2, slim);
      });

      // grapes: with their bunch, and each on a small spring of its own
      var span = 46 * (set.reach < 1 ? 0.5 : 1), q;
      for (i = 0; i < G; i++) {
        q = i * 4;
        var gr = grapes[i], front = 1 - 0.5 * smooth(-60 * set.reach, 60 * set.reach, gr[2]);
        hang(main, gr[0], gr[1], gr[2], grapeMove, i * 2);
        var gx = gr[0] + grapeMove[i * 2], gy = gr[1] + grapeMove[i * 2 + 1], fx = 0, fy = 0;
        if (here) {
          var ox = gx - pointer.x, oy = gy - pointer.y, dd = ox * ox + oy * oy, close = Math.exp(-dd / (span * span)), far = Math.sqrt(dd) + 6;
          fx = ox / far * close * 5.5 * front + pointer.vx * close * 0.006 * front; fy = oy / far * close * 5.5 * front + pointer.vy * close * 0.006 * front;
        }
        if (gustAt(gr[0], gr[1])) { own[q + 2] += gust[0] * 85 * S * grapeLoose[i]; own[q + 3] += gust[1] * 85 * S * grapeLoose[i]; }
        own[q + 2] = (own[q + 2] + (fx * (set.reach < 1 ? 0.4 : 1) - own[q] - main.swingV * 1.6 * S) * 210 * grapeLoose[i] * dt) * Math.exp(-dt * 5.5);
        own[q + 3] = (own[q + 3] + (fy * (set.reach < 1 ? 0.4 : 1) - own[q + 1]) * 210 * grapeLoose[i] * dt) * Math.exp(-dt * 5.5);
        own[q] = clamp(own[q] + own[q + 2] * dt, -9, 9); own[q + 1] = clamp(own[q + 1] + own[q + 3] * dt, -9, 9);
        grapeMove[i * 2] += own[q]; grapeMove[i * 2 + 1] += own[q + 1];
      }
      for (i = 0; i < over.length; i++) { grapeMove[(G + i) * 2] = grapeMove[over[i] * 2]; grapeMove[(G + i) * 2 + 1] = grapeMove[over[i] * 2 + 1]; }

      // lamps and small lights: brighter near the pointer, and one after the other when a gust passes
      lights.forEach(function (l) {
        var dx = l.x - lamp.x, dy = l.y - lamp.y, near = here ? Math.exp(-(dx * dx + dy * dy) / (26000 * set.reach * set.reach)) : 0;
        if (gustAt(l.x, l.y)) l.glow = Math.min(2.2, l.glow + 1.7);
        l.glow += (near * 1.1 - l.glow) * (1 - Math.exp(-dt / (near > l.glow ? 0.12 : 0.7)));
      });

      // fireflies, in px of the hero
      flies.forEach(function (fly) {
        if (fly.x < -1e3) { fly.x = random(0, size[0]); fly.y = random(size[1] * 0.2, size[1]); }
        var a = wave(t * 0.35 * fly.tempo + fly.phase) * 5, ax = Math.cos(a) * 15, ay = Math.sin(a) * 11 - 2.5;
        if (here) {
          var px = pointer.x * place[2] + place[0] - fly.x, py = pointer.y * place[2] + place[1] - fly.y, d = Math.sqrt(px * px + py * py) || 1;
          if (d < 260 && !fly.tap) { var pull = (1 - d / 260) * (d > 54 ? 95 : -70); ax += px / d * pull - py / d * 55 * (1 - d / 260); ay += py / d * pull + px / d * 55 * (1 - d / 260); }
        }
        fly.tap = Math.max(0, fly.tap - dt);                                  // from under a finger they fly slowly, on a way of their own
        if (!fly.tap && gustAt((fly.x - place[0]) / place[2], (fly.y - place[1]) / place[2])) { fly.vx += gust[0] * 260; fly.vy += gust[1] * 260; fly.flash = 1; }
        fly.vx = (fly.vx + ax * dt) * Math.exp(-dt * 0.9); fly.vy = (fly.vy + ay * dt) * Math.exp(-dt * 0.9);
        fly.x += fly.vx * dt; fly.y += fly.vy * dt; fly.flash *= Math.exp(-dt * 1.2);
        if (fly.x < -20) { fly.x = size[0] + 19; fly.clear = 0; } else if (fly.x > size[0] + 20) { fly.x = -19; fly.clear = 0; }
        if (fly.y < menu - 4) fly.vy += 30 * dt; else if (fly.y > size[1] - 24) fly.vy -= 34 * dt;
        var clear = smooth(4, 20, room(fly.x, fly.y));                        // out where a word stands
        fly.clear = Math.min(clear, fly.clear + dt / 0.6);
        fly.hidden = clear < 0.05 ? fly.hidden + dt : 0;
        if (fly.hidden > 0.8) {                                               // nobody sees it there: it goes on where there is room
          var nx = random(6, size[0] - 6), ny = random(menu + 2, Math.max(menu + 6, floor - 4));
          if (room(nx, ny) > 12) { fly.x = nx; fly.y = ny; fly.vx = fly.vy = fly.hidden = fly.clear = 0; }
        }
        var qx = lamp.x * place[2] + place[0] - fly.x, qy = lamp.y * place[2] + place[1] - fly.y;
        fly.near += ((here ? Math.exp(-(qx * qx + qy * qy) / 32000) : 0) - fly.near) * (1 - Math.exp(-dt / 0.15));
      });

      // falling leaves, in px of the picture: they swing from side to side like a pendulum, slower at the ends, and turn
      if (set.falls && breath && (due -= dt) < 0) { due = random(set.leaf.every[0], set.leaf.every[1]); fall(); }
      falling = falling.filter(function (l) {
        l.age += dt; l.at += dt * l.tempo;
        var g = smooth(0, 0.7, l.age), c = Math.cos(l.at), drag = Math.exp(-dt * 1.3);
        if (gustAt(l.x, l.y)) { l.vx += gust[0] * 180; l.vy += Math.max(-0.15, gust[1]) * 200; l.spin += gust[0] * 2.5; }
        if (push > 1) { var dx = l.x - pointer.x, dy = l.y - pointer.y, near = Math.exp(-(dx * dx + dy * dy) / 9000) * 1.6 * dt; l.vx += pointer.vx * near; l.vy += pointer.vy * near; }
        l.vx = clamp(l.vx, -300, 300) * drag; l.vy = clamp(l.vy, -45, 200) * drag; l.spin += (l.way * 0.9 - l.spin) * (1 - drag);
        l.x += (g * (dim ? 46 : 72) * c + l.vx) * dt; l.y += (g * (42 + 40 * c * c) + l.vy) * dt;
        l.turn += l.spin * dt;
        var x = l.x * k0 + place[0], y = l.y * k0 + place[1], a = open(x - 40, y), b = open(x + 40, y);
        if (dim) l.vx += (beyond(x, 24, size[0] - 24) * -6 - l.vx * 0.5) * dt;                // on a phone words stand everywhere below: it sinks on behind them, faint
        else if (Math.min(a, b) < 70) l.vx += clamp(b - a, -80, 80) * 5 * dt;       // it keeps to the open sky between words and cards
        if (dim) l.seen += clamp(Math.max(dim, smooth(14, 34, room(x, y))) - l.seen, -2.2 * dt, 1.1 * dt);
        else l.seen = Math.min(l.seen, smooth(small(26), small(58), room(x, y)));           // it is gone before it touches a word, and stays so
        return l.seen > 0.02 && y < size[1] + 60 && x > -60 && x < size[0] + 60;
      });
      pointer.vx *= Math.exp(-dt / 0.06); pointer.vy *= Math.exp(-dt / 0.06);
    }
    /* a distance under the leaves, on a smaller vine too (an event's page) */
    function small(px) { return px * Math.min(1, place[2]); }
    /* how much open sky there is round a point: up to the next word, card or edge of the window */
    function open(x, y) { return Math.max(0, Math.min(room(x, y), room(x, y, cards), x, size[0] - x)); }
    /* a leaf comes loose: at the place nearest to x (px of the hero), or anywhere, most often at the main bunch; where it has
       open sky on its way, if there is such a place, else above a card, and nowhere if it could hardly be seen. One after the
       other: after a double click two would fall as one lump, so the second one follows when the first is on its way */
    function fall(x) {
      var places = set.falls.map(function (p) { return [p[0] * place[2] + place[0], Math.max(p[1] * place[2] + place[1], menu + (dim ? 24 : small(54))), p[2]]; })      // clear of the menu on the widest screens too
        .filter(function (p) { return p[0] > 40 && p[0] < size[0] - 40 && room(p[0], p[1]) > (dim ? 20 : small(56)) && room(p[0], p[1], cards); });
      function sky(p) { return Math.max(open(p[0] - 60, p[1] + 110), open(p[0] + 60, p[1] + 110)) > 40; }
      if (places.some(sky)) places = places.filter(sky);
      var last = falling[falling.length - 1], p, way = Math.random() < 0.5 ? -1 : 1;
      if (!places.length || falling.length > 2) return;
      if (last && last.age < 2.2) { due = Math.min(due, 2.25 - last.age); return; }
      if (x === undefined) p = places[Math.floor(Math.random() * (Math.random() < 0.5 ? Math.min(2, places.length) : places.length))];
      else p = places.reduce(function (a, b) { return Math.abs(b[0] - x) < Math.abs(a[0] - x) ? b : a; });
      falling.push({ near: p[2], x: (p[0] - place[0]) / place[2] + random(-14, 14), y: (p[1] - place[1]) / place[2], vx: 0, vy: 0, age: 0, at: way * Math.PI / 2 + random(-0.4, 0.4), tempo: random(1.9, 2.4), way: way, turn: random(-0.7, 0.7), spin: 0, size: random(set.leaf.size[0], set.leaf.size[1]), seen: 1 });
    }

    // ------------------------------------------------------------------ drawing
    function use(p) { gl.useProgram(p.id); gl.uniform4f(p.u.u_place, place[0], place[1], place[2], 0); gl.uniform2f(p.u.u_size, size[0], size[1]); }
    function light(p) { gl.uniform2f(p.u.u_menu, (menu * 0.5 - place[1]) / place[2], (menu * 1.7 - place[1]) / place[2]); gl.uniform4f(p.u.u_lamp, lamp.x, lamp.y, lamp.power * breeze, 9500 * set.reach * set.reach); }
    function drawPart(m, shift, answer) {
      var p = P.part;
      use(p); light(p);
      gl.uniform2f(p.u.u_sheet, data.sheet[0], data.sheet[1]);
      gl.uniform2f(p.u.u_shift, -pointer.lean * shift * breeze, 0);
      gl.uniform4f(p.u.u_answer, answer[0], answer[1], answer[2], answer[3]); gl.uniform1f(p.u.u_seen, 1);
      gl.bindVertexArray(m.vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, m.moves); gl.bufferSubData(gl.ARRAY_BUFFER, 0, m.move);
      gl.drawElements(gl.TRIANGLES, m.count, gl.UNSIGNED_SHORT, 0);
    }
    function drawGrapes(shift, again) {
      var p = P.grape;
      use(p); light(p);
      gl.uniform2f(p.u.u_sheet, data.sheet[0], data.sheet[1]);
      gl.uniform2f(p.u.u_shift, -pointer.lean * shift * breeze, 0);
      gl.uniform4f(p.u.u_from, box[0], box[1], box[4], box[5]);
      gl.uniform1f(p.u.u_scale, box[2] / box[6]);
      gl.uniform1f(p.u.u_turned, Math.max(breeze * breeze * (3 - 2 * breeze), smooth(0.03, 0.13, Math.abs(main.turn))));
      gl.bindVertexArray(again ? overVao : grapeVao);
      if (!again) { gl.bindBuffer(gl.ARRAY_BUFFER, grapeMoves); gl.bufferSubData(gl.ARRAY_BUFFER, 0, grapeMove); }
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, again ? over.length : G);
    }
    /* a falling leaf, each half on its own: they are folded along the middle vein, so the light falls on them differently */
    function drawLeaf(l) {
      var p = P.part, b = data.parts.loose, w = b[6] / 2, turn = l.turn, fold = 0.38 + 0.14 * Math.sin(l.at * 1.7), lean = 0.5 * Math.sin(l.at * 0.7), a = -0.55 * Math.sin(l.at) + 0.2 * l.way;
      var c = Math.cos(a) * l.size, s = Math.sin(a) * l.size, halves = [1, -1];
      if (Math.sin(turn + fold) > Math.sin(fold - turn)) halves.reverse();     // the nearer half last
      use(p); light(p);
      gl.uniform2f(p.u.u_sheet, data.sheet[0], data.sheet[1]); gl.uniform2f(p.u.u_shift, -pointer.lean * 4 * breeze, 0);
      gl.uniform1f(p.u.u_seen, l.seen * smooth(0, 0.6, l.age) * smooth(0.06, 0.6, breeze));      // none hangs in the air at rest
      gl.bindVertexArray(leafVao); gl.bindBuffer(gl.ARRAY_BUFFER, leafBuffer);
      halves.forEach(function (h) {
        var f = turn + h * fold, X = h * w * Math.cos(f), Z = h * w * Math.sin(f), face = 0.85 * Math.cos(f) - 0.45 * Math.sin(f), corners = [];
        [0, 1].forEach(function (y) { [0, 1].forEach(function (x) {
          var q = X * x, r = (y - 0.48) * b[7] * Math.cos(lean) + Z * x * Math.sin(lean);
          corners.push(l.x + q * c - r * s, l.y + q * s + r * c, b[0] + b[2] * (0.5 + 0.5 * h * x), b[1] + b[3] * y);
        }); });
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, new Float32Array(corners));
        gl.uniform4f(p.u.u_answer, 0.9, 0.6, face > 0 ? 0.55 + 0.6 * face : 0.5 - 0.3 * face, 0);      // its back is in the shade
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      });
    }
    function drawFalling(near) { falling.forEach(function (l) { if (l.near === near) drawLeaf(l); }); }
    var filled = 0;
    function spot(x, y, r, kind, hue, power) {
      if (power <= 0.004) return;
      spots.set([x, y, r, kind, hue[0], hue[1], hue[2], power], filled * 8);
      filled++;
    }
    function drawSpots(from) {
      if (filled === from) return;
      use(P.glow);
      gl.bindVertexArray(glowVao);
      gl.bindBuffer(gl.ARRAY_BUFFER, spotBuffer);
      gl.bufferSubData(gl.ARRAY_BUFFER, from * 32, spots.subarray(from * 8, filled * 8));
      gl.vertexAttribPointer(spotAt, 4, gl.FLOAT, false, 32, from * 32);
      gl.vertexAttribPointer(hueAt, 4, gl.FLOAT, false, 32, from * 32 + 16);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, filled - from);
    }
    function shine(fly) { return fly.clear * (0.12 + 0.75 * Math.pow(0.5 + 0.5 * wave(time * 0.8 * fly.tempo + fly.phase * 3), 1.6) + fly.flash + 1.1 * fly.near); }
    /* how far the leaves have moved at a point: the small lights hang in them */
    function leafMove(m, x, y) {
      var b = data.parts[m.name], cx = clamp(Math.round((x - b[4]) / b[6] * m.nx), 0, m.nx), cy = clamp(Math.round((y - b[5]) / b[7] * m.ny), 0, m.ny), i = (cy * (m.nx + 1) + cx) * 2;
      return [m.move[i], m.move[i + 1]];
    }

    function draw() {
      var t = time, k = place[2], from;
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.bindTexture(gl.TEXTURE_2D, texture);
      drawPart(parts.sky, 0, [0, 0, 1, 1]);
      filled = 0;
      lamps.forEach(function (l) {
        var flicker = 1 + breeze * (0.20 * wave(t * 1.1 + l.phase) + 0.05 * wave(t * 6 + l.phase));
        spot(l.x + breeze * (3.5 * wave(t * 0.5 + l.x * 0.004) + pointer.lean * 3), l.y + breeze * 2 * wave(t * 0.7 + l.phase), l.r * (1 + 0.12 * l.glow), 0, HUES[0], l.power * flicker * (1 + 0.9 * l.glow));
      });
      if (t > 0.5) {
        use(P.wire); gl.uniform1f(P.wire.u.u_shown, smooth(0.5, 3, t)); gl.bindVertexArray(wireVao);
        wires.forEach(function (w) { if (w[1] > 3) gl.drawArrays(gl.TRIANGLE_STRIP, w[0], w[1]); });
      }
      string.forEach(function (l) {                                          // they stay on when the vine rests
        var since = t - l.late;
        if (since > 0 && place[0] + l.x * k > -12 * l.r * k) spot(l.x + breeze * 2.5 * wave(t * 0.5 + l.x * 0.004), l.y + breeze * 1.5 * wave(t * 0.7 + l.phase), l.r * (1 + 0.15 * l.glow), 0, l.hue,
          l.free * l.power * smooth(0, 0.35, since) * (0.72 + breeze * (0.28 * wave(t * 1.5 * l.tempo + l.phase) + 0.9 * Math.exp(-since * 2.6)) + 1.1 * l.glow));
      });
      spot(lamp.x, lamp.y, 46 * set.reach, 2, GOLD, 0.6 * lamp.power * breeze * (0.5 + 0.5 * lamp.on));
      drawSpots(0);
      set.order.forEach(function (part) {
        var m = parts[part];
        if (m.leaf) {
          if (part === "front") drawFalling(0);
          drawPart(m, m.leaf.shift, [0.4, part === "back" ? 0.75 : 0.5, 1, 0]);
          if (part === "front") { if (over.length) drawGrapes(main.shift, true); drawFalling(1); }
        }
        else {
          drawPart(m, m.bunch.shift, [1.2, 0.25, part === "main" ? 1 - 0.62 * smooth(0.02, 0.16, Math.abs(m.bunch.turn)) : 1, 0]);
          if (part === "main") drawGrapes(m.bunch.shift);
        }
      });
      from = filled;
      sparks.forEach(function (s) {
        var twinkle = 0.62 + 0.38 * wave(t * 1.6 * s.tempo + s.phase), at = leafMove(parts.front, s.x, s.y);
        spot(s.x + at[0] - pointer.lean * 4 * breeze, s.y + at[1], 4.2 * (0.6 + 0.4 * set.reach), 1, s.hue, breeze * (0.85 * twinkle + 1.3 * s.glow));
      });
      flies.forEach(function (fly) {
        spot((fly.x - place[0]) / k, (fly.y - place[1]) / k, fly.r * (1 + 0.6 * fly.near) / k, 1, fly.hue, breeze * shine(fly));
      });
      // the firefly that carries the light: round the pointer, or along the grapes; out where a word stands, as the others
      var cx = lamp.x + lamp.on * 26 * set.reach * Math.cos(t * 1.9), cy = lamp.y + lamp.on * 20 * set.reach * Math.sin(t * 2.6);
      spot(cx, cy, (2.4 + lamp.on) * (0.6 + 0.4 * set.reach), 1, HUES[0], breeze * 0.95 * smooth(4, 18, room(cx * k + place[0], cy * k + place[1])));
      drawSpots(from);
    }

    return {
      step: step, draw: draw,
      calm: function (yes) { breath = yes ? 0 : 1; },
      fit: function (view) { var old = size, w = view.size[0], h = view.size[1]; size = view.size; place = view.place; words = view.words; cards = view.cards || []; floor = view.floor; menu = view.menu || 64; hangString(); flies.forEach(function (fly) { if (fly.x > -1e3) { fly.x *= w / old[0]; fly.y *= h / old[1]; } }); },
      /* the pointer, in px of the hero */
      move: function (x, y, dt) {
        x = (x - place[0]) / place[2]; y = (y - place[1]) / place[2];
        if (pointer.inside && dt > 0 && dt < 0.12) { pointer.vx = clamp((x - pointer.x) / dt, -2200, 2200) * 0.5 + pointer.vx * 0.5; pointer.vy = clamp((y - pointer.y) / dt, -2200, 2200) * 0.5 + pointer.vy * 0.5; }
        pointer.x = x; pointer.y = y; pointer.inside = true; pointer.seen = time;
      },
      leave: function () { pointer.inside = false; pointer.vx = pointer.vy = 0; },
      /* a click or tap: it takes a leaf along. Under a finger the seven fireflies that shine least at this moment fly up as
         well, each on the one of three ways where it has most room: beside words they would be out at once */
      gust: function (x, y, power, finger) {
        if (set.falls) fall(x);
        if (finger) flies.slice().sort(function (a, b) { return shine(a) - shine(b); }).slice(0, 7).forEach(function (fly, i) {
          for (var n = 0, most = -1, a; n < 3; n++) {
            var way = i * 0.9 + n * 2.1 + random(0, 0.5), free = Math.min(20, room(x + Math.cos(way) * 38, y + Math.sin(way) * 38));
            if (free > most) { most = free; a = way; }
          }
          var far = random(3, 16), fast = random(24, 70);
          fly.x = x + Math.cos(a) * far; fly.y = y + Math.sin(a) * far; fly.vx = Math.cos(a) * fast; fly.vy = Math.sin(a) * fast; fly.hidden = 0; fly.clear = fly.flash = 1; fly.tap = 1.1;
        });
        waves.push({ x: (x - place[0]) / place[2], y: (y - place[1]) / place[2], r: 0, was: 0, power: power });
      },
      rock: function (d) {                                                   // the page scrolls: everything that hangs lags behind
        bunches.forEach(function (b, i) { b.liftV += clamp(d, -60, 60) * 0.9 * S; b.swingV += clamp(d, -60, 60) * 0.0022 * (i % 2 ? -1 : 1); });
        ["back", "front"].forEach(function (part) { var m = parts[part]; for (var i = 0; i < m.n; i++) m.speed[i * 2 + 1] += clamp(d, -60, 60) * m.loose[i] * 1.6 * S; });
      },
      state: function () { return { time: time, breeze: breeze, lit: string.filter(function (l) { return l.free > 0.5 && l.x * place[2] + place[0] > 0; }).length, swing: main.swing, turn: main.turn, lamp: [lamp.x, lamp.y, lamp.power], here: pointer.inside, waves: waves.length, falling: falling.length,
        cards: cards.length, again: haste < 1, sparks: flies.filter(function (fly) { return fly.tap; }).length }; }
    };
  }

  // ------------------------------------------------------------------------------------------------ the player
  function context(canvas, always) {
    var gl = canvas.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false, powerPreference: "low-power", failIfMajorPerformanceCaveat: !always });
    if (!gl || always) return gl;
    // not every browser owns up to a "graphics card" that is only the processor: ask for its name
    var name = String(gl.getParameter(gl.RENDERER)), more = /^WebKit/.test(name) && gl.getExtension("WEBGL_debug_renderer_info");
    if (more) name = String(gl.getParameter(more.UNMASKED_RENDERER_WEBGL));
    return /swiftshader|llvmpipe|softpipe|basic render/i.test(name) ? null : gl;
  }

  /* Draws one vine and keeps time. take(message) is what the page tells it, tell(message) what it answers:
     { live } the first picture stands · { gone: why } it has given up · { quality } it draws fewer pixels from now on */
  function Player(tell) {
    var vine = null, gl = null, canvas = null, view = null, quality = 1;
    var on = false, always = false, raf = 0, last = 0, eager = -1e9, stopAt = 0, frames = 0, late = 0, spent = 0;

    function end() {                                                          // and the graphics card's memory is free at once
      cancelAnimationFrame(raf);
      var free = gl && gl.getExtension("WEBGL_lose_context");
      raf = 0; on = false; vine = gl = null;
      if (free) free.loseContext();
    }
    function gone(why) { end(); tell({ gone: why }); }
    function start(m) {
      canvas = m.canvas; view = m.view; quality = m.quality; on = m.on; always = m.always;
      var mine = gl = context(canvas, always);
      if (!gl) return gone("no graphics card for WebGL 2");
      canvas.addEventListener("webglcontextlost", function (e) { e.preventDefault(); if (gl === mine) gone("the graphics card is busy elsewhere"); });
      files(m.scene).then(function (f) {
        if (gl !== mine) return;
        vine = Vine(gl, m.scene, f[0], f[1], m.again);
        fit();
        vine.draw();
        tell({ live: true });
        loop();
      }).catch(function (e) { if (gl === mine) gone(String((e && e.message) || e)); });
    }
    function fit() {
      if (!vine) return;
      var w = Math.max(1, Math.round(view.size[0] * view.ratio * quality)), h = Math.max(1, Math.round(view.size[1] * view.ratio * quality));
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; gl.viewport(0, 0, w, h); }
      vine.fit(view);
      vine.draw();
    }
    function loop() { if (!raf && on && vine) { last = performance.now(); raf = requestAnimationFrame(frame); } }
    function frame(now) {
      raf = 0;
      if (!on || !vine || (stopAt && now > stopAt)) return;
      raf = requestAnimationFrame(frame);
      var gap = now - last;
      if (gap < (now - eager < 2500 ? 1000 / 60 : 1000 / 40) - 3) return;    // up to 60 pictures a second while the reader plays with it, else about 30 to 45: an even share of the screen's rate
      last = now;
      for (var rest = Math.min(gap, 60) / 1000; rest > 0.0005; rest -= 1 / 90) vine.step(Math.min(rest, 1 / 90));
      vine.draw();
      // too slow for 4 seconds: fewer pixels; still too slow: the still picture
      frames++;
      if (gap > 45) late++;
      spent += Math.min(gap, 1000);
      if (spent < 4000) return;
      if (late > frames * 0.55 && !always) {
        if (quality < 0.6) return gone("too slow");
        quality -= 0.25;
        tell({ quality: quality });
        fit();
      }
      frames = late = spent = 0;
    }

    return {
      take: function (m) {
        if (m.do === "start") return start(m);
        if (m.do === "end") return end();
        if (m.do === "fit") { view = m.view; fit(); }
        else if (m.do === "run") { on = m.on; if (on) { stopAt = 0; if (vine) vine.calm(false); loop(); } }
        else if (m.do === "rest" && vine) { stopAt = performance.now() + 5000; vine.calm(true); }
        else if (m.do === "state") tell({ state: Object.assign({ quality: quality, running: !!raf }, vine ? vine.state() : {}), ask: m.ask });
        else if (vine) {
          eager = performance.now();
          if (m.do === "move") vine.move(m.x, m.y, m.dt);
          else if (m.do === "leave") vine.leave();
          else if (m.do === "gust") vine.gust(m.x, m.y, m.power, m.finger);
          else if (m.do === "rock") vine.rock(m.by);
        }
      }
    };
  }

  if (!PAGE) {                                                               // in the worker
    var player = Player(function (m) { self.postMessage(m); });
    self.onmessage = function (e) {
      if (e.data.do !== "can") return player.take(e.data);
      var can = false;
      try { can = !!context(new OffscreenCanvas(1, 1), e.data.always); } catch (x) { /* this browser draws no WebGL in workers */ }
      self.postMessage({ can: can });
    };
    return;
  }

  // ------------------------------------------------------------------------------------------------ the page
  var root = document.documentElement, KEEP = "gvlv-hero";
  function media(q) { return window.matchMedia ? window.matchMedia(q) : { matches: false }; }
  var LESS = media("(prefers-reduced-motion: reduce)"), FORCED = media("(forced-colors: active)");
  var REST_AFTER = media("(pointer: coarse)").matches ? 60000 : 180000;      // ms without a touch, key or scroll

  function Hero(hero) {
    var scene = "", canvas = null, worker = null, send = null, live = false, box = null, sent = "", asks = [];
    var shown = true, resting = false, restTimer = 0, armed = -1e4, moved = 0, inside = false, keys = false, scrolled = window.scrollY, waiting = 0;
    // what this tab has learnt about the device: "still" = too slow, or how many of the pixels to draw (0.5, 0.75)
    var learnt = "";
    try { learnt = sessionStorage.getItem(KEEP) || ""; } catch (e) { /* no storage */ }
    function learn(v) { learnt = String(v); try { sessionStorage.setItem(KEEP, learnt); } catch (e) { /* no storage */ } }

    /* the scene that main.css shows here, or "" for the still picture */
    function wanted() {
      if (learnt === "still" || LESS.matches || FORCED.matches || root.getAttribute("data-motion") === "reduce" || root.getAttribute("data-contrast") === "high") return "";
      return getComputedStyle(hero).getPropertyValue("--scene").trim();
    }
    /* how large the hero is, where in it the picture hangs, and where words stand; null = not to be found out */
    function look() {
      var w = hero.clientWidth, h = hero.clientHeight, c = getComputedStyle(canvas), wide = parseFloat(c.backgroundSize);
      // --art-at as the browser has worked it out: "709.2px 0px", or "calc(100% + 24px) -14px"
      var at = /^(.*\S)\s+(-?[\d.]+)px$/.exec(c.backgroundPosition.replace(/calc\((-?[\d.]+px)\)/g, "$1"));
      if (!w || !h || !at || !(wide > 0)) return null;
      var share = /(-?[\d.]+)%/.exec(at[1]), px = /([+-])?\s*(-?[\d.]+)px/.exec(at[1]);
      var left = (share ? (w - wide) * parseFloat(share[1]) / 100 : 0) + (px ? parseFloat(px[2]) * (px[1] === "-" ? -1 : 1) : 0);
      // floor: where a panel lies over the hero's lower edge, if there is one (main.css: .page-overlap, .hero-side)
      var floor = h, top = hero.getBoundingClientRect().top;
      document.querySelectorAll(".page-overlap, .hero-side").forEach(function (panel) {
        if (panel.offsetWidth && panel.getBoundingClientRect().top > top + h / 2) floor = Math.min(floor, h + (parseFloat(getComputedStyle(panel).marginTop) || 0));
      });
      return { size: [w, h], place: [left, parseFloat(at[2]), wide / SCENES[scene].width], words: texts(), cards: cards(), floor: floor,
        menu: menuEnd(), ratio: Math.min(window.devicePixelRatio || 1, 2.5, Math.sqrt(2600000 / (w * h))) };
    }
    /* the height of the menu (more than 64px in the app on a phone whose clock and camera take the top of the screen) and of
       the notice that may hang under it (pwa.js). As it is seen: with larger text a phone's menu is zoomed out */
    function menuEnd() {
      return [".site-header", ".pwa-bar:not([hidden])"].reduce(function (y, css) { var e = document.querySelector(css); return y + (e ? e.getBoundingClientRect().height : 0); }, 0) || 64;
    }
    /* the cards that lie on the hero, as boxes in px of it */
    function cards() {
      var b = hero.getBoundingClientRect();
      return [].map.call(document.querySelectorAll(".gv-hero-aside, .hero-aside"), function (e) { return e.getBoundingClientRect(); })
        .filter(function (r) { return r.width && r.top < b.bottom - 60; }).map(function (r) { return [r.left - b.left, r.top - b.top, r.right - b.left, r.bottom - b.top].map(Math.round); });
    }
    /* left, top, right, bottom of every line of the text, every button, icon and picture, and of the menu, in px of the hero */
    function texts() {
      var b = hero.getBoundingClientRect(), range = document.createRange(), boxes = [[0, -99, b.width, menuEnd() - 4]];
      function add(r) { if (r.width > 2 && r.height > 2) boxes.push([r.left - b.left, r.top - b.top, r.right - b.left, r.bottom - b.top].map(Math.round)); }
      function seen(e) { return !e.checkVisibility || e.checkVisibility({ visibilityProperty: true }); }      // not in a closed list
      hero.querySelectorAll(".gv-hero-copy").forEach(function (copy) {
        for (var walk = document.createTreeWalker(copy, 4 /* text */), n; (n = walk.nextNode());) {
          if (!n.data.trim() || !seen(n.parentElement)) continue;
          range.selectNodeContents(n);
          Array.prototype.forEach.call(range.getClientRects(), add);
        }
        copy.querySelectorAll("a, button, svg, img, [class*=pill], [class*=icon]").forEach(function (e) { if (seen(e)) add(e.getBoundingClientRect()); });
      });
      return boxes;
    }

    function start(name) {
      scene = name;
      canvas = document.createElement("canvas");
      canvas.className = "hero-live";
      canvas.setAttribute("aria-hidden", "true");
      hero.insertBefore(canvas, hero.firstChild);
      var view = look(), mine = canvas, always = root.getAttribute("data-vine") === "always", given = false;
      if (!view) return stop("no place");
      var first = { do: "start", scene: name, view: view, always: always, on: awake() && !resting, quality: parseFloat(learnt) || 1,
        again: document.referrer.indexOf(location.origin + "/") === 0 };      // from another page of the site
      sent = JSON.stringify(view);
      function heard(m) {
        if (canvas !== mine) return;
        if (m.live) { live = true; hero.classList.add("is-live"); update(); }
        else if (m.gone) { if (m.gone === "too slow") learn("still"); stop(m.gone); }
        else if (m.quality) learn(m.quality);
        else if (m.state) { var ask = asks[m.ask]; delete asks[m.ask]; if (ask) ask(Object.assign({ scene: name, worker: !!worker, live: live }, m.state)); }
      }
      function here() {                                                      // no worker for this: draw on the page itself
        if (worker) { worker.terminate(); worker = null; }
        var player = Player(heard);
        send = function (m) { player.take(m); };
        first.canvas = mine;
        send(first);
      }
      try { worker = window.Worker && window.OffscreenCanvas && canvas.transferControlToOffscreen ? new Worker(SELF) : null; } catch (e) { worker = null; }
      if (!worker) return here();
      worker.onerror = function () { if (canvas !== mine) return; if (given) stop("the worker has failed"); else here(); };
      worker.onmessage = function (e) {
        if (canvas !== mine) return;
        if (e.data.can === undefined) return heard(e.data);
        if (!e.data.can) return here();
        given = true;
        first.canvas = mine.transferControlToOffscreen();
        send = function (m, things) { worker.postMessage(m, things || []); };
        send(first, [first.canvas]);
      };
      worker.postMessage({ do: "can", always: always });
    }
    /* back to the still picture. why = for good, on this page; or, when a file did not come because the device is offline,
       until it is back */
    function stop(why) {
      if (why) {
        if (window.console) console.info("[hero] the still picture stays:", why);
        if (!live && navigator.onLine === false) {                           // (the network often needs a moment more than the browser's word)
          var was = learnt;
          window.addEventListener("online", function () { setTimeout(function () { learnt = was; soon(); }, 2000); }, { once: true });
        }
        learnt = "still";
      }
      if (send && !worker) send({ do: "end" });                              // (a worker takes all of it along)
      scene = sent = ""; live = false; send = null;
      asks.forEach(function (ask) { ask({ scene: "", live: false }); }); asks = [];
      hero.classList.remove("is-live");
      if (worker) { worker.terminate(); worker = null; }
      if (canvas) { canvas.remove(); canvas = null; }
    }

    /* after anything that can change the scene, its place or the words */
    function update() {
      waiting = 0;
      var next = wanted();
      if (next !== scene || (next && !SCENES[next])) { stop(); if (SCENES[next]) start(next); return; }
      if (!live) return;
      var view = look(), now = JSON.stringify(view);
      if (view && now !== sent) { sent = now; send({ do: "fit", view: view }); }
      run();
    }
    function soon() { if (!waiting) waiting = requestAnimationFrame(update); }
    /* seen by the reader: not under a presentation, the booth's display or the raffle's big screen (they make the page below
       them inert, or tell so on <html class>, which is watched below), nor under a video that fills the screen */
    function awake() {
      var full = document.fullscreenElement;
      return shown && !document.hidden && !hero.closest("[inert]") && !/-presenting\b/.test(root.className) && !(full && !full.contains(hero));
    }
    function run() { if (live) send({ do: "run", on: awake() && !resting }); }
    /* the reader is there: the vine wakes up, and rests REST_AFTER from now */
    function stir() {
      var now = performance.now();
      if (resting) { resting = false; run(); }
      if (now - armed < 1000) return;
      armed = now;
      clearTimeout(restTimer);
      restTimer = setTimeout(function () { resting = true; if (live) send({ do: "rest" }); }, REST_AFTER);
    }
    /* where in the hero an event is, or null */
    function spot(e) {
      if (!live || !awake()) return null;
      var b = hero.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top;
      return x >= 0 && y >= 0 && x <= b.width && y <= b.height ? { x: x, y: y } : null;
    }
    function leave() { if (inside) { inside = false; if (live) send({ do: "leave" }); } }

    // on the window: the menu above and the cards on the hero are not inside it
    var quiet = { passive: true };
    window.addEventListener("pointermove", function (e) {
      var p = spot(e), dt = (e.timeStamp - moved) / 1000;
      moved = e.timeStamp; keys = false;
      if (!p) return leave();
      inside = true; stir();
      send({ do: "move", x: p.x, y: p.y, dt: dt });
    }, quiet);
    window.addEventListener("pointerdown", function (e) {
      var p = spot(e);
      keys = false;
      if (!p) return;
      inside = true; stir();
      send({ do: "move", x: p.x, y: p.y, dt: 0 });
      var finger = e.pointerType === "touch";
      send({ do: "gust", x: p.x, y: p.y, power: finger ? 0.7 : 1, finger: finger });
    }, quiet);
    ["pointerup", "pointercancel"].forEach(function (type) { window.addEventListener(type, function (e) { if (e.pointerType !== "mouse") leave(); }, quiet); });
    root.addEventListener("pointerleave", leave);
    window.addEventListener("scroll", function () {
      var by = window.scrollY - scrolled;
      scrolled += by;
      if (live && shown) { stir(); send({ do: "rock", by: by }); }
    }, quiet);
    // with the keyboard the lantern goes to the link or button that has the focus
    window.addEventListener("keydown", function () { stir(); keys = true; }, quiet);
    document.addEventListener("focusin", function (e) {
      if (!keys) return;
      var b = e.target.getBoundingClientRect(), p = spot({ clientX: b.left + b.width / 2, clientY: b.top + b.height / 2 });
      if (!p) return leave();
      inside = true;
      send({ do: "move", x: p.x, y: p.y, dt: 0 });
    });
    document.addEventListener("visibilitychange", function () { stir(); run(); });
    if (window.IntersectionObserver) new IntersectionObserver(function (all) { shown = all[all.length - 1].isIntersecting; if (shown) stir(); run(); }).observe(hero);
    if (window.ResizeObserver) { var sizes = new ResizeObserver(soon); sizes.observe(hero); hero.querySelectorAll(".gv-hero-copy").forEach(function (c) { sizes.observe(c); }); }
    window.addEventListener("resize", soon);
    document.addEventListener("fullscreenchange", soon);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(soon);
    [LESS, FORCED].forEach(function (m) { if (m.addEventListener) m.addEventListener("change", soon); });
    new MutationObserver(soon).observe(root, { attributes: true, attributeFilter: ["data-motion", "data-saver", "data-contrast", "data-text", "data-spacing", "class"] });
    stir();
    update();
    return {
      /* for tests and the curious: what the vine is doing, as a promise */
      state: function () { return new Promise(function (done) { if (!live) return done({ scene: "", live: false }); asks.push(done); send({ do: "state", ask: asks.length - 1 }); }); }
    };
  }

  function begin() {
    var hero = document.querySelector(".gv-hero, .page-hero");
    if (hero) window.GVHero = Hero(hero);
  }
  // after everything that the page itself needs
  function later() { if (window.requestIdleCallback) requestIdleCallback(begin, { timeout: 1500 }); else setTimeout(begin, 200); }
  if (document.readyState === "complete") later(); else window.addEventListener("load", later);
})();
