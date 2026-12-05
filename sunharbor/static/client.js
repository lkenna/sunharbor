(() => {
  "use strict";

  const TILE = 28;
  const canvas = document.getElementById("town-canvas");
  const ctx = canvas.getContext("2d");

  const portraitCanvas = document.getElementById("npc-portrait-canvas");
  const pCtx = portraitCanvas.getContext("2d");

  const state = {
    boot: null,
    world: null,
    debugOpen: false,
    showLos: true,
    showGrid: false,
    showTruth: true,
    selectedNpcId: null,
    lastDialogueByNpc: {},
    hoverTile: null,
    walkQueue: [],
    lastPath: [],
    playerRenderPos: null,
    npcRenderPos: {},
    floaters: [],
    autoPlayTimer: null,
    zoom: 1.15,
    moveCooldown: 0,
    keysDown: new Set(),
  };

  const AESTHETIC_COLORS = {
    cozy_knit: "#c97a4b",
    smart_casual: "#3d6b99",
    artsy_vintage: "#8c4f7a",
    athleisure: "#3c8d76",
    evening_chic: "#2e3559",
    coastal_breezy: "#4c96ad",
  };

  const HAIR_PALETTE = [
    "#3b2416", "#6b3e26", "#b87a3d", "#242124",
    "#8c3b2b", "#57412d", "#c99b52", "#4a2c40",
  ];

  const SKIN_PALETTE = [
    "#f3cfb3", "#e5b895", "#d19c74", "#b57c56", "#8d5839", "#f7dcc6",
  ];

  function hashStr(str) {
    let h = 2166136261;
    for (let i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }

  function addFloater(tileX, tileY, text, color = "#fff6d6") {
    state.floaters.push({ x: tileX + 0.5, y: tileY, text, color, life: 1.0 });
  }

  async function apiGet(url) {
    const res = await fetch(url);
    return res.json();
  }

  async function apiPost(url, body) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return res.json();
  }

  function debugQueryFlag() {
    return state.debugOpen && state.showTruth;
  }

  function applyWorldSnapshot(snap) {
    if (!snap || !snap.player) return;
    state.world = snap;
    if (!state.playerRenderPos) {
      state.playerRenderPos = [snap.player.pos[0], snap.player.pos[1]];
    }
    for (const npc of snap.npcs) {
      if (!state.npcRenderPos[npc.person_id]) {
        state.npcRenderPos[npc.person_id] = [npc.pos[0], npc.pos[1]];
      }
    }
    updateHud();
    if (state.selectedNpcId) {
      renderNpcCard();
    }
  }

  async function refreshState() {
    const snap = await apiGet(`/api/state?debug=${debugQueryFlag() ? 1 : 0}`);
    applyWorldSnapshot(snap);
  }

  async function stepSlots(slots = 1) {
    state.walkQueue = [];
    const snap = await apiPost("/api/step", { slots, debug: debugQueryFlag() });
    applyWorldSnapshot(snap);
    if (snap.step_notes && snap.step_notes.length > 0) {
      addFloater(state.world.player.pos[0], state.world.player.pos[1] - 0.5, "Date Resolved!", "#ffd97d");
    }
  }

  async function moveStep(dx, dy) {
    state.walkQueue = [];
    const snap = await apiPost("/api/move", { dx, dy, debug: debugQueryFlag() });
    if (snap.move_result && snap.move_result.moved) {
      state.lastPath = snap.move_result.path || [];
    }
    applyWorldSnapshot(snap);
  }

  async function movePathTo(tx, ty) {
    const snap = await apiPost("/api/move", { target_x: tx, target_y: ty, debug: debugQueryFlag() });
    if (snap.move_result && snap.move_result.moved && snap.move_result.path.length > 0) {
      state.lastPath = snap.move_result.path;
      state.walkQueue = snap.move_result.path.slice();
    }
    // Update world state immediately while visual sprite walks the waypoints smoothly
    const prevRender = state.playerRenderPos ? [...state.playerRenderPos] : null;
    applyWorldSnapshot(snap);
    if (prevRender) {
      state.playerRenderPos = prevRender;
    }
  }

  async function interactNpc(npcId, action) {
    const payload = { npc_id: npcId, action, debug: debugQueryFlag() };
    if (action === "gift") {
      payload.gift_id = document.getElementById("sel-gift").value;
    }
    const res = await apiPost("/api/interact", payload);
    if (!res.ok) {
      addFloater(state.world.player.pos[0], state.world.player.pos[1] - 0.5, res.error || "Too far!", "#ff9e8a");
      if (state.selectedNpcId === npcId) {
        document.getElementById("npc-range-hint").textContent = res.error || "";
      }
      return;
    }
    if (res.interaction) {
      state.lastDialogueByNpc[npcId] = res.interaction.dialogue;
      const npcObj = res.npcs.find((n) => n.person_id === npcId);
      if (npcObj) {
        const tag = action === "chat" ? "+Spark" : action === "gift" ? "Gift!" : "Date Invite!";
        addFloater(npcObj.pos[0], npcObj.pos[1] - 0.4, tag, "#ffe48f");
      }
    }
    applyWorldSnapshot(res);
  }

  function formatLabel(raw) {
    return (raw || "").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  }

  function updateHud() {
    if (!state.world) return;
    const { clock, player, town_stats, events } = state.world;

    document.getElementById("hud-location").textContent =
      player.venue_name ? `${player.venue_name}` : "Sunharbor Town Streets";
    document.getElementById("hud-season-badge").textContent = formatLabel(clock.season);
    document.getElementById("hud-day-label").textContent =
      `Day ${clock.day_of_season} (${formatLabel(clock.day_of_week).slice(0, 3)})`;
    document.getElementById("hud-slot-label").textContent = formatLabel(clock.time_slot);
    document.getElementById("hud-weather-label").textContent = formatLabel(clock.weather);
    document.getElementById("hud-cash").textContent = String(player.cash);
    document.getElementById("hud-battery").textContent = `${Math.round(player.battery * 100)}%`;

    const festEl = document.getElementById("hud-festival-banner");
    if (clock.festival) {
      festEl.textContent = `Festival: ${clock.festival}`;
      festEl.classList.remove("hidden");
    } else {
      festEl.classList.add("hidden");
    }

    const ledgerPill = document.getElementById("dbg-ledger-pill");
    if (town_stats.cash_conserved) {
      ledgerPill.textContent = "Ledger: $0 Drift";
      ledgerPill.className = "ledger-ok";
    } else {
      ledgerPill.textContent = `Drift: $${town_stats.ledger_discrepancy}`;
      ledgerPill.className = "ledger-bad";
    }

    const hTile = state.hoverTile ? `(${state.hoverTile[0]}, ${state.hoverTile[1]})` : "(-, -)";
    document.getElementById("dbg-hover-info").textContent =
      `Hover: ${hTile} | Player: (${player.pos[0]}, ${player.pos[1]})`;
    document.getElementById("dbg-town-summary").textContent =
      `Seed ${town_stats.seed} · NPCs ${town_stats.npc_count} · Dates ${town_stats.dates_completed} · Couples ${town_stats.exclusive_couples} · Town $${town_stats.circulating_cash}`;

    const logEl = document.getElementById("dbg-event-log");
    logEl.innerHTML = "";
    for (const ev of [...events].reverse()) {
      const li = document.createElement("li");
      li.textContent = `[S${ev.slot}] ${ev.text}`;
      logEl.appendChild(li);
    }
  }

  function drawCharacterSprite(g, px, py, size, seedKey, aesthetic, isPlayer, bobOffset = 0) {
    const h = hashStr(seedKey);
    const skin = isPlayer ? "#f2c9a5" : SKIN_PALETTE[h % SKIN_PALETTE.length];
    const hair = isPlayer ? "#4a2c18" : HAIR_PALETTE[(h >>> 3) % HAIR_PALETTE.length];
    const shirt = isPlayer ? "#d9534f" : (AESTHETIC_COLORS[aesthetic] || "#4c80a8");
    const pants = isPlayer ? "#2d4b73" : "#3a3f4d";

    // Ground shadow
    g.fillStyle = "rgba(0, 0, 0, 0.28)";
    g.beginPath();
    g.ellipse(px + size * 0.5, py + size * 0.88, size * 0.32, size * 0.14, 0, 0, Math.PI * 2);
    g.fill();

    const y = py + bobOffset;
    // Legs / boots
    g.fillStyle = pants;
    g.fillRect(px + size * 0.30, y + size * 0.62, size * 0.16, size * 0.24);
    g.fillRect(px + size * 0.54, y + size * 0.62, size * 0.16, size * 0.24);

    // Torso / jacket
    g.fillStyle = shirt;
    g.fillRect(px + size * 0.24, y + size * 0.38, size * 0.52, size * 0.28);

    // Head
    g.fillStyle = skin;
    g.fillRect(px + size * 0.28, y + size * 0.14, size * 0.44, size * 0.27);

    // Hair cap
    g.fillStyle = hair;
    g.fillRect(px + size * 0.26, y + size * 0.10, size * 0.48, size * 0.11);
    g.fillRect(px + size * 0.25, y + size * 0.14, size * 0.08, size * 0.14);
    g.fillRect(px + size * 0.67, y + size * 0.14, size * 0.08, size * 0.14);

    // Eyes
    g.fillStyle = "#1f1712";
    g.fillRect(px + size * 0.37, y + size * 0.25, Math.max(2, size * 0.06), Math.max(2, size * 0.06));
    g.fillRect(px + size * 0.56, y + size * 0.25, Math.max(2, size * 0.06), Math.max(2, size * 0.06));
  }

  function renderNpcCard() {
    const card = document.getElementById("npc-card");
    if (!state.world || !state.selectedNpcId) {
      card.classList.add("hidden");
      return;
    }
    const npc = state.world.npcs.find((n) => n.person_id === state.selectedNpcId);
    if (!npc) {
      card.classList.add("hidden");
      return;
    }
    card.classList.remove("hidden");

    pCtx.clearRect(0, 0, 72, 72);
    pCtx.fillStyle = npc.in_los ? "#cfe2c4" : "#8c969e";
    pCtx.fillRect(0, 0, 72, 72);
    drawCharacterSprite(pCtx, 8, 6, 56, npc.person_id, npc.outfit_aesthetic, false, 0);

    document.getElementById("npc-stage-pill").textContent = formatLabel(npc.epistemic.stage);
    document.getElementById("npc-name").textContent = npc.full_name;
    const locTxt = npc.venue_id ? formatLabel(npc.venue_id) : formatLabel(npc.activity);
    document.getElementById("npc-meta").textContent =
      `${npc.age} · ${npc.pronouns} · ${npc.job_title} · ${npc.mood_band} (${locTxt})`;

    const defaultLine = npc.can_interact
      ? `"Hey ${state.world.player.full_name.split(" ")[0]}! Nice running into you here."`
      : `(Walk within 3 tiles of ${npc.full_name} or enter the same venue to talk.)`;
    document.getElementById("npc-dialogue-line").textContent =
      state.lastDialogueByNpc[npc.person_id] ? `"${state.lastDialogueByNpc[npc.person_id]}"` : defaultLine;

    document.getElementById("npc-spark").textContent = npc.epistemic.spark.toFixed(1);
    document.getElementById("npc-comfort").textContent = npc.epistemic.comfort.toFixed(1);
    document.getElementById("npc-trust").textContent = npc.epistemic.trust.toFixed(1);
    document.getElementById("npc-known-interests").textContent =
      npc.epistemic.known_interests.length > 0
        ? npc.epistemic.known_interests.map(formatLabel).join(", ")
        : "Unknown yet (chat to learn)";

    const canAct = npc.can_interact;
    document.getElementById("btn-act-chat").disabled = !canAct;
    document.getElementById("btn-act-gift").disabled = !canAct;
    document.getElementById("btn-act-date").disabled = !canAct;
    document.getElementById("npc-range-hint").textContent = canAct
      ? ""
      : "Click near them on the map to walk over";

    const truthEl = document.getElementById("npc-debug-truth");
    if (state.debugOpen && state.showTruth && npc.debug_ground_truth) {
      const gt = npc.debug_ground_truth;
      const tb = gt.their_feelings_toward_player;
      truthEl.classList.remove("hidden");
      truthEl.innerHTML =
        `<b>[DEBUG OMNISCIENT INSPECTOR]</b> Cash: $${gt.cash} | Battery: ${Math.round(gt.battery * 100)}% | ` +
        `Attachment: <b>${gt.attachment_style}</b> | Love Lang: <b>${gt.love_language}</b><br/>` +
        `Hidden Interests: [${gt.true_interests.join(", ")}] | Hidden Icks: [${gt.true_icks.join(", ")}]<br/>` +
        `<b>Their True Feelings → You</b>: stage=${tb.stage}, spark=${tb.spark}, comfort=${tb.comfort}, trust=${tb.trust}, awkward=${tb.awkwardness} ` +
        `(Your noisy guess of reciprocity: ${npc.epistemic.perceived_reciprocity}%)`;
    } else {
      truthEl.classList.add("hidden");
    }
  }

  function hasClientLos(x0, y0, x1, y1) {
    if (!state.boot) return true;
    const tiles = state.boot.tiles;
    let cx = x0, cy = y0;
    const dx = Math.abs(x1 - x0);
    const dy = -Math.abs(y1 - y0);
    const sx = x0 < x1 ? 1 : -1;
    const sy = y0 < y1 ? 1 : -1;
    let err = dx + dy;
    while (true) {
      if (!(cx === x0 && cy === y0) && !(cx === x1 && cy === y1)) {
        if (cy < 0 || cy >= state.boot.height || cx < 0 || cx >= state.boot.width) return false;
        if (tiles[cy][cx] === "building_wall") return false;
      }
      if (cx === x1 && cy === y1) break;
      const e2 = 2 * err;
      if (e2 >= dy) { err += dy; cx += sx; }
      if (e2 <= dx) { err += dx; cy += sy; }
    }
    return true;
  }

  function resizeCanvas() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }

  function cameraOrigin() {
    const px = state.playerRenderPos ? state.playerRenderPos[0] : 20;
    const py = state.playerRenderPos ? state.playerRenderPos[1] : 18;
    const ts = TILE * state.zoom;
    const mapW = state.boot.width * ts;
    const mapH = state.boot.height * ts;
    let camX = (px + 0.5) * ts - canvas.width * 0.5;
    let camY = (py + 0.5) * ts - canvas.height * 0.5;
    if (mapW > canvas.width) camX = Math.max(0, Math.min(mapW - canvas.width, camX));
    else camX = (mapW - canvas.width) * 0.5;
    if (mapH > canvas.height) camY = Math.max(0, Math.min(mapH - canvas.height, camY));
    else camY = (mapH - canvas.height) * 0.5;
    return { camX, camY, ts };
  }

  function screenToTile(clientX, clientY) {
    if (!state.boot) return null;
    const { camX, camY, ts } = cameraOrigin();
    const tx = Math.floor((clientX + camX) / ts);
    const ty = Math.floor((clientY + camY) / ts);
    if (tx < 0 || ty < 0 || tx >= state.boot.width || ty >= state.boot.height) return null;
    return [tx, ty];
  }

  function drawTile(x, y, kind, ts, px, py, timeSec, isNight) {
    const seed = (x * 73856093) ^ (y * 19349663);
    if (kind === "harbor_water") {
      ctx.fillStyle = "#29698c";
      ctx.fillRect(px, py, ts + 0.6, ts + 0.6);
      const wave = Math.sin(timeSec * 2.4 + x * 0.7 + y * 0.5);
      if (wave > 0.35) {
        ctx.fillStyle = "rgba(210, 242, 255, 0.45)";
        ctx.fillRect(px + ts * 0.18, py + ts * 0.42, ts * 0.52, Math.max(2, ts * 0.09));
      }
      return;
    }
    if (kind === "boardwalk") {
      ctx.fillStyle = "#b5834e";
      ctx.fillRect(px, py, ts + 0.6, ts + 0.6);
      ctx.fillStyle = "#8f6235";
      ctx.fillRect(px, py + ts * 0.48, ts, Math.max(1, ts * 0.06));
      ctx.fillRect(px, py + ts * 0.94, ts, Math.max(1, ts * 0.06));
      return;
    }
    if (kind === "park_lawn") {
      ctx.fillStyle = ((x + y) & 1) === 0 ? "#6da34d" : "#669b47";
      ctx.fillRect(px, py, ts + 0.6, ts + 0.6);
      if ((seed & 15) === 1) {
        ctx.fillStyle = "#f7e379";
        ctx.fillRect(px + ts * 0.35, py + ts * 0.35, Math.max(2, ts * 0.14), Math.max(2, ts * 0.14));
      } else if ((seed & 31) === 4) {
        ctx.fillStyle = "#3f7030";
        ctx.beginPath();
        ctx.arc(px + ts * 0.5, py + ts * 0.48, ts * 0.28, 0, Math.PI * 2);
        ctx.fill();
      }
      return;
    }
    if (kind === "cobble_plaza") {
      ctx.fillStyle = ((x + y) & 1) === 0 ? "#cbbba0" : "#c3b296";
      ctx.fillRect(px, py, ts + 0.6, ts + 0.6);
      ctx.strokeStyle = "rgba(110, 90, 68, 0.22)";
      ctx.strokeRect(px + 2, py + 2, ts - 4, ts - 4);
      return;
    }
    if (kind === "indoor_floor") {
      ctx.fillStyle = ((x + y) & 1) === 0 ? "#d9ae7e" : "#cfa372";
      ctx.fillRect(px, py, ts + 0.6, ts + 0.6);
      return;
    }
    if (kind === "building_wall") {
      ctx.fillStyle = "#6e4736";
      ctx.fillRect(px, py, ts + 0.6, ts + 0.6);
      ctx.fillStyle = "#8a5a44";
      ctx.fillRect(px + 1, py + 1, ts - 2, ts * 0.42);
      if (((x + y) % 3) === 0 && x > 1 && y > 1 && y < state.boot.height - 2) {
        ctx.fillStyle = isNight ? "#ffda75" : "#a8d2e6";
        ctx.fillRect(px + ts * 0.28, py + ts * 0.24, ts * 0.44, ts * 0.38);
      }
      return;
    }
    // Default sidewalk / quiet neighborhood lane
    ctx.fillStyle = ((x + y) & 1) === 0 ? "#82ad62" : "#7ca65d";
    ctx.fillRect(px, py, ts + 0.6, ts + 0.6);
    ctx.fillStyle = "rgba(216, 202, 174, 0.42)";
    ctx.fillRect(px + ts * 0.15, py + ts * 0.15, ts * 0.70, ts * 0.70);
  }

  function stepAnimations(dt) {
    if (!state.world) return;

    // Keyboard continuous movement
    if (state.moveCooldown > 0) state.moveCooldown -= dt;
    if (state.moveCooldown <= 0 && document.activeElement.tagName !== "INPUT") {
      let dx = 0, dy = 0;
      if (state.keysDown.has("KeyW") || state.keysDown.has("ArrowUp")) dy = -1;
      else if (state.keysDown.has("KeyS") || state.keysDown.has("ArrowDown")) dy = 1;
      else if (state.keysDown.has("KeyA") || state.keysDown.has("ArrowLeft")) dx = -1;
      else if (state.keysDown.has("KeyD") || state.keysDown.has("ArrowRight")) dx = 1;
      if (dx !== 0 || dy !== 0) {
        state.moveCooldown = 0.13;
        moveStep(dx, dy);
      }
    }

    // Smooth A* click-to-walk interpolation for player
    const targetP = state.walkQueue.length > 0 ? state.walkQueue[0] : state.world.player.pos;
    if (state.playerRenderPos) {
      const speed = state.walkQueue.length > 0 ? 11.0 : 9.0;
      const rx = state.playerRenderPos[0];
      const ry = state.playerRenderPos[1];
      const ddx = targetP[0] - rx;
      const ddy = targetP[1] - ry;
      const dist = Math.hypot(ddx, ddy);
      if (dist < 0.06) {
        state.playerRenderPos[0] = targetP[0];
        state.playerRenderPos[1] = targetP[1];
        if (state.walkQueue.length > 0) state.walkQueue.shift();
      } else {
        const step = Math.min(dist, speed * dt);
        state.playerRenderPos[0] += (ddx / dist) * step;
        state.playerRenderPos[1] += (ddy / dist) * step;
      }
    }

    // Smooth NPC position transitions across slots
    for (const npc of state.world.npcs) {
      const cur = state.npcRenderPos[npc.person_id] || [npc.pos[0], npc.pos[1]];
      cur[0] += (npc.pos[0] - cur[0]) * Math.min(1, dt * 7);
      cur[1] += (npc.pos[1] - cur[1]) * Math.min(1, dt * 7);
      state.npcRenderPos[npc.person_id] = cur;
    }

    // Floating feedback text
    for (let i = state.floaters.length - 1; i >= 0; i--) {
      state.floaters[i].y -= dt * 0.9;
      state.floaters[i].life -= dt * 0.75;
      if (state.floaters[i].life <= 0) state.floaters.splice(i, 1);
    }
  }

  function renderFrame(tsMs) {
    const timeSec = tsMs * 0.001;
    if (state.boot && state.world) {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const { camX, camY, ts } = cameraOrigin();
      const slot = state.world.clock.time_slot;
      const isNight = slot === "evening" || slot === "late_night";

      const xStart = Math.max(0, Math.floor(camX / ts));
      const yStart = Math.max(0, Math.floor(camY / ts));
      const xEnd = Math.min(state.boot.width - 1, Math.ceil((camX + canvas.width) / ts));
      const yEnd = Math.min(state.boot.height - 1, Math.ceil((camY + canvas.height) / ts));

      const pTile = state.world.player.pos;
      const pVid = state.world.player.venue_id;

      // 1. Tilemap + optional LOS fog & grid overlay
      for (let y = yStart; y <= yEnd; y++) {
        for (let x = xStart; x <= xEnd; x++) {
          const sx = x * ts - camX;
          const sy = y * ts - camY;
          drawTile(x, y, state.boot.tiles[y][x], ts, sx, sy, timeSec, isNight);

          if (state.debugOpen && state.showLos) {
            const dist = Math.max(Math.abs(x - pTile[0]), Math.abs(y - pTile[1]));
            const inSight = dist <= 12 && hasClientLos(pTile[0], pTile[1], x, y);
            if (!inSight) {
              ctx.fillStyle = "rgba(14, 20, 30, 0.36)";
              ctx.fillRect(sx, sy, ts + 0.5, ts + 0.5);
            }
          }
          if (state.debugOpen && state.showGrid) {
            ctx.strokeStyle = "rgba(255, 255, 255, 0.16)";
            ctx.strokeRect(sx, sy, ts, ts);
          }
        }
      }

      // 2. Venue doorway mats & wooden signboards
      ctx.font = `bold ${Math.max(10, Math.round(ts * 0.36))}px "Trebuchet MS", sans-serif`;
      ctx.textAlign = "center";
      for (const v of state.boot.venues) {
        const [dx, dy] = v.door_pos;
        const dsx = dx * ts - camX;
        const dsy = dy * ts - camY;
        ctx.fillStyle = "#d99b4e";
        ctx.fillRect(dsx + ts * 0.18, dsy + ts * 0.18, ts * 0.64, ts * 0.64);

        const cx = ((v.interior_bounds[0] + v.interior_bounds[2] + 1) * 0.5) * ts - camX;
        const topY = (v.interior_bounds[1] - 0.55) * ts - camY;
        const label = v.name;
        const tw = ctx.measureText(label).width + 10;
        ctx.fillStyle = "rgba(58, 34, 18, 0.84)";
        ctx.fillRect(cx - tw * 0.5, topY - 12, tw, 17);
        ctx.strokeStyle = "#cfa063";
        ctx.strokeRect(cx - tw * 0.5, topY - 12, tw, 17);
        ctx.fillStyle = "#fff6df";
        ctx.fillText(label, cx, topY + 0.5);
      }

      // 3. Debug A* path preview & LOS sightline rays
      if (state.debugOpen && state.showGrid && state.lastPath.length > 0) {
        ctx.strokeStyle = "#ffe066";
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        for (let i = 0; i < state.lastPath.length; i++) {
          const [px, py] = state.lastPath[i];
          const sx = (px + 0.5) * ts - camX;
          const sy = (py + 0.5) * ts - camY;
          if (i === 0) ctx.moveTo(sx, sy);
          else ctx.lineTo(sx, sy);
        }
        ctx.stroke();
        ctx.lineWidth = 1;
      }

      // 4. Hover tile cursor
      if (state.hoverTile) {
        const [hx, hy] = state.hoverTile;
        ctx.strokeStyle = "rgba(255, 248, 210, 0.75)";
        ctx.lineWidth = 2;
        ctx.strokeRect(hx * ts - camX + 1, hy * ts - camY + 1, ts - 2, ts - 2);
        ctx.lineWidth = 1;
      }

      // 5. Render NPCs + Player sorted by Y for proper top-down depth overlap
      const drawables = [];
      for (const npc of state.world.npcs) {
        const rpos = state.npcRenderPos[npc.person_id] || npc.pos;
        drawables.push({ kind: "npc", y: rpos[1], rpos, npc });
      }
      if (state.playerRenderPos) {
        drawables.push({ kind: "player", y: state.playerRenderPos[1], rpos: state.playerRenderPos });
      }
      drawables.sort((a, b) => a.y - b.y);

      for (const item of drawables) {
        const sx = item.rpos[0] * ts - camX;
        const sy = item.rpos[1] * ts - camY;
        if (item.kind === "player") {
          const bob = state.walkQueue.length > 0 ? Math.sin(timeSec * 16) * 2.0 : 0;
          drawCharacterSprite(ctx, sx, sy - ts * 0.18, ts, "player_hero", "coastal_breezy", true, bob);
          ctx.fillStyle = "#fffbe6";
          ctx.font = `bold ${Math.max(10, Math.round(ts * 0.36))}px sans-serif`;
          ctx.fillText("You", sx + ts * 0.5, sy - ts * 0.22);
        } else {
          const npc = item.npc;
          const visible = npc.in_los || (state.debugOpen && state.showTruth);
          ctx.save();
          if (!npc.in_los) ctx.globalAlpha = state.debugOpen ? 0.48 : 0.22;

          if (state.debugOpen && state.showLos && npc.in_los) {
            ctx.strokeStyle = "rgba(150, 242, 165, 0.45)";
            ctx.beginPath();
            ctx.moveTo((pTile[0] + 0.5) * ts - camX, (pTile[1] + 0.5) * ts - camY);
            ctx.lineTo(sx + ts * 0.5, sy + ts * 0.5);
            ctx.stroke();
          }

          const bob = Math.sin(timeSec * 3.2 + hashStr(npc.person_id) % 7) * 0.8;
          drawCharacterSprite(ctx, sx, sy - ts * 0.18, ts, npc.person_id, npc.outfit_aesthetic, false, bob);

          if (state.selectedNpcId === npc.person_id) {
            ctx.strokeStyle = "#ffd966";
            ctx.lineWidth = 2;
            ctx.strokeRect(sx + 1, sy - ts * 0.16, ts - 2, ts * 1.05);
            ctx.lineWidth = 1;
          }

          if (visible) {
            const firstName = npc.full_name.split(" ")[0];
            const badge = npc.activity.startsWith("on_date:") ? " ♥" : (npc.can_interact ? " •" : "");
            ctx.font = `bold ${Math.max(9.5, Math.round(ts * 0.33))}px sans-serif`;
            ctx.fillStyle = "rgba(25, 16, 10, 0.72)";
            const nw = ctx.measureText(firstName + badge).width + 6;
            ctx.fillRect(sx + ts * 0.5 - nw * 0.5, sy - ts * 0.52, nw, 13);
            ctx.fillStyle = npc.can_interact ? "#ffe699" : "#f2efe9";
            ctx.fillText(firstName + badge, sx + ts * 0.5, sy - ts * 0.20);
          }
          ctx.restore();
        }
      }

      // 6. Time-of-day & coastal weather ambient tint
      if (slot === "evening") {
        ctx.fillStyle = "rgba(230, 126, 72, 0.16)";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      } else if (slot === "late_night") {
        ctx.fillStyle = "rgba(18, 28, 62, 0.34)";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }
      const weather = state.world.clock.weather;
      if (weather === "rain_shower") {
        ctx.strokeStyle = "rgba(185, 220, 255, 0.42)";
        ctx.beginPath();
        for (let i = 0; i < 95; i++) {
          const rx = ((i * 197 + Math.floor(timeSec * 360)) % canvas.width);
          const ry = ((i * 311 + Math.floor(timeSec * 640)) % canvas.height);
          ctx.moveTo(rx, ry);
          ctx.lineTo(rx - 5, ry + 13);
        }
        ctx.stroke();
      } else if (weather === "harbor_fog") {
        ctx.fillStyle = "rgba(220, 232, 240, 0.20)";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }

      // 7. Floating text popups
      ctx.font = "bold 13px sans-serif";
      for (const fl of state.floaters) {
        ctx.globalAlpha = Math.max(0, fl.life);
        ctx.fillStyle = fl.color;
        ctx.fillText(fl.text, fl.x * ts - camX, fl.y * ts - camY);
        ctx.globalAlpha = 1.0;
      }
    }
  }

  let prevTs = performance.now();
  function loop(now) {
    const dt = Math.min(0.08, (now - prevTs) * 0.001);
    prevTs = now;
    stepAnimations(dt);
    renderFrame(now);
    requestAnimationFrame(loop);
  }

  function wireEvents() {
    window.addEventListener("resize", resizeCanvas);
    window.addEventListener("keydown", (e) => {
      state.keysDown.add(e.code);
      if (document.activeElement.tagName === "INPUT") return;
      if (e.code === "Backquote") {
        e.preventDefault();
        toggleDebugDrawer();
      } else if (e.code === "KeyN") {
        stepSlots(1);
      } else if (e.code === "Escape") {
        state.selectedNpcId = null;
        renderNpcCard();
      } else if (e.code === "KeyE" || e.code === "Space") {
        if (!state.world) return;
        const near = state.world.npcs.find((n) => n.can_interact) || state.world.npcs.find((n) => n.in_los);
        if (near) {
          e.preventDefault();
          state.selectedNpcId = near.person_id;
          renderNpcCard();
        }
      }
    });
    window.addEventListener("keyup", (e) => state.keysDown.delete(e.code));

    canvas.addEventListener("mousemove", (e) => {
      state.hoverTile = screenToTile(e.clientX, e.clientY);
      if (state.world && state.debugOpen) {
        const hTile = state.hoverTile ? `(${state.hoverTile[0]}, ${state.hoverTile[1]})` : "(-, -)";
        document.getElementById("dbg-hover-info").textContent =
          `Hover: ${hTile} | Player: (${state.world.player.pos[0]}, ${state.world.player.pos[1]})`;
      }
    });

    canvas.addEventListener("wheel", (e) => {
      e.preventDefault();
      const delta = e.deltaY < 0 ? 0.12 : -0.12;
      state.zoom = Math.max(0.7, Math.min(2.1, state.zoom + delta));
    }, { passive: false });

    canvas.addEventListener("click", (e) => {
      if (!state.world || !state.boot) return;
      const tile = screenToTile(e.clientX, e.clientY);
      if (!tile) return;

      // Check if user clicked an NPC on/near that tile
      const clickedNpc = state.world.npcs.find(
        (n) => (n.in_los || state.debugOpen) && Math.abs(n.pos[0] - tile[0]) <= 0 && Math.abs(n.pos[1] - tile[1]) <= 0
      );
      if (clickedNpc) {
        state.selectedNpcId = clickedNpc.person_id;
        renderNpcCard();
        return;
      }
      movePathTo(tile[0], tile[1]);
    });

    document.getElementById("btn-step-slot").addEventListener("click", () => stepSlots(1));
    document.getElementById("btn-auto-play").addEventListener("click", (e) => {
      if (state.autoPlayTimer) {
        clearInterval(state.autoPlayTimer);
        state.autoPlayTimer = null;
        e.target.textContent = "Auto: Off";
      } else {
        state.autoPlayTimer = setInterval(() => stepSlots(1), 2400);
        e.target.textContent = "Auto: On";
      }
    });

    document.getElementById("btn-toggle-debug").addEventListener("click", toggleDebugDrawer);
    document.getElementById("btn-close-npc").addEventListener("click", () => {
      state.selectedNpcId = null;
      renderNpcCard();
    });

    document.getElementById("btn-act-chat").addEventListener("click", () => {
      if (state.selectedNpcId) interactNpc(state.selectedNpcId, "chat");
    });
    document.getElementById("btn-act-gift").addEventListener("click", () => {
      if (state.selectedNpcId) interactNpc(state.selectedNpcId, "gift");
    });
    document.getElementById("btn-act-date").addEventListener("click", () => {
      if (state.selectedNpcId) interactNpc(state.selectedNpcId, "ask_out");
    });

    document.getElementById("chk-los").addEventListener("change", (e) => { state.showLos = e.target.checked; });
    document.getElementById("chk-grid").addEventListener("change", (e) => { state.showGrid = e.target.checked; });
    document.getElementById("chk-truth").addEventListener("change", async (e) => {
      state.showTruth = e.target.checked;
      await refreshState();
    });

    document.getElementById("dbg-step-1").addEventListener("click", () => stepSlots(1));
    document.getElementById("dbg-step-4").addEventListener("click", () => stepSlots(4));
    document.getElementById("dbg-grant-cash").addEventListener("click", async () => {
      const snap = await apiPost("/api/debug", { cmd: "grant_cash", amount: 100 });
      applyWorldSnapshot(snap);
    });
    document.getElementById("dbg-btn-teleport").addEventListener("click", async () => {
      const vid = document.getElementById("dbg-teleport-venue").value;
      const snap = await apiPost("/api/debug", { cmd: "teleport", venue_id: vid });
      state.playerRenderPos = [snap.player.pos[0], snap.player.pos[1]];
      applyWorldSnapshot(snap);
    });
    document.getElementById("dbg-btn-weather").addEventListener("click", async () => {
      const w = document.getElementById("dbg-weather").value;
      const snap = await apiPost("/api/debug", { cmd: "set_weather", weather: w });
      applyWorldSnapshot(snap);
    });
    document.getElementById("dbg-btn-reset").addEventListener("click", async () => {
      const seed = Number(document.getElementById("dbg-seed").value || 42);
      const pop = Number(document.getElementById("dbg-pop").value || 10);
      state.selectedNpcId = null;
      state.lastDialogueByNpc = {};
      state.npcRenderPos = {};
      state.playerRenderPos = null;
      const snap = await apiPost("/api/debug", { cmd: "reset", seed, pop });
      applyWorldSnapshot(snap);
    });
  }

  async function toggleDebugDrawer() {
    state.debugOpen = !state.debugOpen;
    document.getElementById("debug-drawer").classList.toggle("hidden", !state.debugOpen);
    await refreshState();
  }

  async function init() {
    resizeCanvas();
    wireEvents();
    state.boot = await apiGet("/api/bootstrap");

    const giftSel = document.getElementById("sel-gift");
    for (const gf of state.boot.gifts) {
      const opt = document.createElement("option");
      opt.value = gf.gift_id;
      opt.textContent = `${gf.name} ($${gf.price})`;
      giftSel.appendChild(opt);
    }

    const tpSel = document.getElementById("dbg-teleport-venue");
    for (const v of state.boot.venues) {
      const opt = document.createElement("option");
      opt.value = v.venue_id;
      opt.textContent = v.name;
      tpSel.appendChild(opt);
    }

    const wSel = document.getElementById("dbg-weather");
    for (const w of state.boot.weathers) {
      const opt = document.createElement("option");
      opt.value = w;
      opt.textContent = formatLabel(w);
      wSel.appendChild(opt);
    }

    await refreshState();
    requestAnimationFrame(loop);
  }

  init();
})();
