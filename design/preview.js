(() => {
  const spec = JSON.parse(document.getElementById("pico-design-spec").textContent);
  const binary = JSON.parse(document.getElementById("pico-design-assets").textContent);
  const app = document.getElementById("app");
  const index = values => Object.fromEntries(values.map(item => [item.id, item]));
  const nodes = index(spec.nodes), states = index(spec.states), actions = index(spec.actions);
  const assets = index(spec.assets), surfaces = index(spec.surfaces), transitions = index(spec.transitions);
  const {cities, copy} = nodes.scene.props;
  const params = new URLSearchParams(location.search);
  const requested = cities.find(entry => entry.sites.some(site => site.id === params.get("site")));
  let city = requested || cities[0];
  let site = city.sites.find(entry => entry.id === params.get("site")) || city.sites[0];
  let view = site.views.find(entry => entry.id === params.get("view")) || site.views[0];
  let phase = params.has("view") ? "loading" : spec.dataCases[params.get("case")]?.state || spec.initialStateId;
  let inspecting = false;
  let needsAnotherLook = false;
  let viewport;
  let marker;
  let token = 0;
  const historyKey = "city-traces.observations.v1";
  const history = Object.create(null);
  try { Object.assign(history, JSON.parse(localStorage.getItem(historyKey)) || {}); } catch { /* File previews can block storage. */ }

  app.style.setProperty("--window-width", surfaces.catalog.defaultSize.width + "px");
  for (const [name, value] of Object.entries(spec.theme.brandColors)) app.style.setProperty("--" + name, value);

  function observed(id) {
    return Array.isArray(history[id]) ? history[id] : [];
  }
  function progress() {
    const points = site.views.filter(entry => entry.discovery);
    const completed = observed(site.id);
    const done = points.every(entry => completed.includes(entry.id));
    const text = copy.progress.replace("{seen}", points.filter(entry => completed.includes(entry.id)).length)
      .replace("{total}", points.length);
    return done ? `${text} · ${copy.complete}` : text;
  }
  function cityProgress() {
    const points = city.sites.flatMap(entry =>
      entry.views.filter(view => view.discovery).map(view => ({site: entry.id, view: view.id})));
    const done = points.filter(entry => observed(entry.site).includes(entry.view)).length;
    const text = copy.progress.replace("{seen}", done).replace("{total}", points.length);
    return points.length && done === points.length ? `${text} · ${copy.complete}` : text;
  }
  function labels() {
    const point = view.discovery;
    let note = view.note;
    if (inspecting && point) {
      note = observed(site.id).includes(view.id) ? `${point.title} · ${point.explanation}` : point.question;
      if (needsAnotherLook) note += `\n${copy.reconsider}`;
    }
    return {
      cityName: city.name, district: site.district, siteName: site.name,
      siteLead: site.lead, siteBrief: site.brief || "", siteCover: site.cover, enterLabel: site.enterLabel, returnLabel: copy.returnLabel,
      viewName: phase === "loading" ? copy.loading : phase === "error" ? copy.failed : view.name,
      viewCaption: phase === "tour" ? `${view.medium || site.medium || copy.sceneLabel} · ${copy.draghint}　${progress()}` : "",
      viewNote: phase === "tour" ? note : "", progress: progress(), cityProgress: cityProgress(), inspectLabel: copy.discover,
      pointTitle: point ? copy.marker.replace("{title}", point.title) : "", hasPoint: phase === "tour" && Boolean(point),
      canInspect: phase === "tour" && Boolean(point) && !inspecting,
    };
  }
  function reset() { inspecting = false; needsAnotherLook = false; }
  function act(id, value) {
    switch (id) {
      case "select-city":
        city = cities.find(entry => entry.id === value);
        site = city.sites[0]; view = site.views[0]; reset(); render(); return;
      case "select-site":
        site = city.sites.find(entry => entry.id === value);
        view = site.views[0]; reset(); render(); return;
      case "select-view": {
        const next = site.views.find(entry => entry.id === value);
        if (next === view) return;
        view = next; reset(); render(true); viewport?.view(view); return;
      }
      case "inspect-point":
        if (!view.discovery || phase !== "tour" || inspecting) return;
        inspecting = true; render(true, id); return;
      case "answer-point": {
        if (!view.discovery || !inspecting || phase !== "tour") return;
        needsAnotherLook = value !== view.discovery.answer;
        if (!needsAnotherLook) {
          history[site.id] = [...new Set([...observed(site.id), view.id])];
          try { localStorage.setItem(historyKey, JSON.stringify(history)); } catch { /* Keep the current visit usable. */ }
        }
        render(true, id); return;
      }
    }
    const event = actions[id];
    const transition = id === "leave-stage" ? transitions[`leave-stage-${phase}`] : transitions[event.transitionId];
    if (transition?.from !== phase) return;
    const keep = phase === "loading" && transition.to === "tour";
    phase = transition.to;
    if (phase === "catalog") { view = site.views[0]; reset(); }
    render(keep);
  }
  function project(position) {
    if (!marker) return;
    marker.hidden = !position;
    if (position) {
      marker.style.left = `${position[0]}%`;
      marker.style.top = `${position[1]}%`;
    }
  }
  function render(keep=false, focusAction) {
    const current = ++token;
    const activeControl = document.activeElement?.id;
    const canvasHost = keep ? document.getElementById("scene") : null;
    canvasHost?.querySelector("#scene-point")?.remove();
    if (!keep) { viewport?.dispose(); viewport = null; }
    marker = null;
    const [surfaceId, root] = Object.entries(states[phase].surfaceRoots)[0];
    const overrides = spec.responsiveRules.filter(rule => rule.surfaceId === surfaceId &&
      app.clientWidth <= rule.when.maxWidthDp).flatMap(rule => rule.overrides);
    const text = labels();
    const repeats = {
      cities: cities.length > 1 ? cities : [], sites: city.sites, views: site.views,
      answers: inspecting && !observed(site.id).includes(view.id) ?
        (view.discovery?.choices || []).map((title, id) => ({title, id})) : [],
    };
    const selected = {cities: city.id, sites: site.id, views: view.id};
    function renderNode(id, row) {
      const n = nodes[id];
      const binding = n.bindings || {};
      if (n.visibleInStates && !n.visibleInStates.includes(phase) || binding.visible && !text[binding.visible]) return null;
      let item;
      if (n.kind === "layout") {
        item = document.createElement("div");
        const layout = overrides.find(rule => rule.nodeId === id)?.layout ?? n.layout;
        item.style.flexDirection = layout.mode === "column" ? "column" : "row";
        if (layout.justify) item.style.justifyContent = layout.justify;
        if (layout.align) item.style.alignItems = layout.align;
        if (layout.gapDp) item.style.gap = `${layout.gapDp}px`;
        if (layout.paddingDp) item.style.padding = `${layout.paddingDp}px`;
      } else if (n.kind === "text") {
        const type = spec.theme.typography[n.textStyle.typography];
        const heading = id.endsWith("name") || id === "view-heading";
        item = document.createElement(id === "city" ? "h1" : heading ? "h2" : "p");
        item.textContent = binding.text ? text[binding.text] : n.content;
        Object.assign(item.style, {fontFamily: `${type.family}, system-ui`, fontSize: `${type.sizeDp}px`,
          lineHeight: `${type.lineHeightDp}px`, fontWeight: type.weight, color: spec.theme.brandColors[n.textStyle.color]});
      } else if (n.kind === "media") {
        item = document.createElement("img");
        item.src = binary[text[binding.asset] || assets[n.assetId].src] || "";
        item.alt = site.caption;
      } else if (n.kind === "spatialui") {
        item = document.createElement(n.component);
        for (const [key, val] of Object.entries(n.props)) item.setAttribute(key, val);
        if (binding.text) item.setAttribute("text", (row ?? text)[binding.text]);
        for (const [event, action] of Object.entries(n.events)) {
          item.addEventListener(event, () => act(action, row?.id));
        }
        const active = binding.selected && selected[binding.repeat] === row.id;
        if (binding.selected) item.setAttribute("aria-pressed", String(active));
        const emphasis = active || id === "enter" || id === "scene-point";
        item.setAttribute("container-color", emphasis ? spec.theme.brandColors.bronze : "var(--sui-fill-primary)");
        item.setAttribute("content-color", emphasis ? spec.theme.brandColors.ink : "var(--sui-label-primary-light)");
        if (id === "scene-point") { marker = item; marker.hidden = true; }
      } else {
        item = canvasHost || document.createElement("div");
        if (n.accessibilityLabel) item.setAttribute("aria-label", n.accessibilityLabel);
      }
      if (n.appearance?.fill) {
        const {fill, opacity=1, radiusDp=0} = n.appearance;
        item.dataset.designSurface = id;
        item.style.setProperty("--pico-design-surface-fill", `color-mix(in srgb, var(--${fill}) ${opacity * 100}%, transparent)`);
        item.style.borderRadius = `${radiusDp}px`;
      }
      item.id = row ? `${id}-${row.id}` : id;
      item.dataset.kind = n.kind;
      for (const childId of n.children || []) {
        const repeat = nodes[childId].bindings?.repeat;
        const children = repeat ? repeats[repeat].map(entry => renderNode(childId, entry)) : [renderNode(childId)];
        item.append(...children.filter(Boolean));
      }
      return item;
    }
    app.replaceChildren(renderNode(root));
    app.dataset.phase = phase;
    const target = focusAction || keep && phase === "tour" && !inspecting ?
      document.getElementById(inspecting && !observed(site.id).includes(view.id) ?
        "answer-template-0" : `view-template-${view.id}`) : document.getElementById(activeControl);
    target?.shadowRoot?.querySelector("button")?.focus({preventScroll:true});
    if (keep) viewport?.repaint?.();
    if (phase === "loading" && !viewport) {
      viewport = DispatchBoard.mount(document.getElementById("scene"), site, binary[site.asset],
        () => { if (current === token) act(nodes.scene.events.loaded); },
        error => { if (current === token) { console.warn(error); act(nodes.scene.events.failed); } },
        project);
      viewport.view(view);
    }
  }
  render();
})();
