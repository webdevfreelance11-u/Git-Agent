(function () {
  var state = { records: [], query: "", category: "" };
  var groups = document.getElementById("groups");
  var meta = document.getElementById("meta");
  var rawJson = document.getElementById("rawJson");
  var search = document.getElementById("search");
  var category = document.getElementById("category");
  var ui = {
    owner: document.getElementById("ctlOwner"),
    repo: document.getElementById("ctlRepo"),
    branch: document.getElementById("ctlBranch"),
    token: document.getElementById("ctlToken"),
    training: document.getElementById("ctlTraining"),
    sql: document.getElementById("ctlSql"),
    status: document.getElementById("ctlStatus"),
    runs: document.getElementById("ctlRuns")
  };
  var settings = { owner: "", repo: "", branch: "main", token: "" };
  var trainingSha = "";

  window.addEventListener("error", function (event) {
    var statusElement = document.getElementById("ctlStatus");
    if (statusElement) statusElement.textContent = "Page error: " + event.message;
  });

  function node(tag, className, text) {
    var item = document.createElement(tag);
    if (className) item.className = className;
    if (text !== undefined && text !== null) item.textContent = String(text);
    return item;
  }

  function load() {
    fetch("data.json", { cache: "no-store" })
      .then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return response.json();
      })
      .then(function (records) {
        state.records = Array.isArray(records) ? records : [];
        meta.textContent = state.records.length + " repositories collected from docs/data.json";
        rawJson.textContent = JSON.stringify(state.records, null, 2);
        fillCategories();
        render();
      })
      .catch(function (error) {
        meta.textContent = "Could not load data.json: " + error.message;
        rawJson.textContent = error.message;
      });
  }

  function fillCategories() {
    while (category.options.length > 1) category.remove(1);
    var seen = {};
    state.records.forEach(function (record) {
      if (record.category) seen[record.category] = true;
    });
    Object.keys(seen).sort().forEach(function (slug) {
      var option = document.createElement("option");
      option.value = slug;
      option.textContent = slug;
      category.appendChild(option);
    });
  }

  function matches(record) {
    if (state.category && record.category !== state.category) return false;
    var query = state.query.trim().toLowerCase();
    if (!query) return true;
    var haystack = [
      record.name, record.description, record.category, record.language,
      record.license, (record.tags || []).join(" "), (record.installing || []).join(" ")
    ].join(" ").toLowerCase();
    return haystack.indexOf(query) !== -1;
  }

  function makeCard(record) {
    var card = node("article", "card");
    var link = node("a", null, record.name || record.link);
    link.href = record.link;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    card.appendChild(link);

    if (record.description) card.appendChild(node("p", "desc", record.description));

    var bits = [];
    if (record.language) bits.push(record.language);
    if (record.stars !== null && record.stars !== undefined) bits.push(record.stars + " stars");
    if (record.license) bits.push(record.license);
    if (record.collected_at) bits.push(String(record.collected_at).slice(0, 10));
    if (bits.length) card.appendChild(node("p", "meta", bits.join(" · ")));

    if (record.tags && record.tags.length) {
      var tags = node("div", "tags");
      record.tags.slice(0, 10).forEach(function (tag) { tags.appendChild(node("span", "tag", tag)); });
      card.appendChild(tags);
    }

    if (record.installing && record.installing.length) {
      var install = node("div", "install");
      record.installing.forEach(function (command) {
        var row = node("div");
        row.appendChild(node("code", null, command));
        var copy = node("button", null, "Copy");
        copy.type = "button";
        copy.addEventListener("click", function () {
          if (navigator.clipboard) navigator.clipboard.writeText(command);
          copy.textContent = "Copied";
          setTimeout(function () { copy.textContent = "Copy"; }, 1200);
        });
        row.appendChild(copy);
        install.appendChild(row);
      });
      card.appendChild(install);
    }
    return card;
  }

  function render() {
    groups.textContent = "";
    var filtered = state.records.filter(matches);
    if (!filtered.length) {
      groups.appendChild(node("p", "empty", "No repositories match this filter."));
      return;
    }
    var buckets = {};
    filtered.forEach(function (record) {
      var key = record.category || "other";
      if (!buckets[key]) buckets[key] = [];
      buckets[key].push(record);
    });
    Object.keys(buckets).sort().forEach(function (slug) {
      var section = node("section", "group");
      var heading = node("h2", null, slug);
      heading.appendChild(node("span", "count", "  " + buckets[slug].length));
      section.appendChild(heading);
      var grid = node("div", "grid");
      buckets[slug].forEach(function (record) { grid.appendChild(makeCard(record)); });
      section.appendChild(grid);
      groups.appendChild(section);
    });
  }

  search.addEventListener("input", function () {
    state.query = search.value;
    render();
  });
  category.addEventListener("change", function () {
    state.category = category.value;
    render();
  });

  function setStatus(text) {
    ui.status.textContent = text;
  }

  function deriveRepo() {
    var host = window.location.hostname;
    var parts = window.location.pathname.split("/").filter(function (part) { return part; });
    if (/^[A-Za-z0-9-]+\.github\.io$/.test(host) && parts.length) {
      return { owner: host.split(".")[0], repo: parts[0] };
    }
    return { owner: "", repo: "" };
  }

  function syncSettings() {
    settings.owner = ui.owner.value.trim();
    settings.repo = ui.repo.value.trim();
    settings.branch = ui.branch.value.trim() || "main";
    settings.token = ui.token.value.trim();
  }

  function restoreSettings() {
    var stored = {};
    var token = "";
    try {
      stored = JSON.parse(localStorage.getItem("rka.settings") || "{}") || {};
      token = localStorage.getItem("rka.token") || "";
    } catch (error) {
      stored = {};
      token = "";
    }
    var derived = deriveRepo();
    settings.owner = stored.owner || derived.owner || "";
    settings.repo = stored.repo || derived.repo || "";
    settings.branch = stored.branch || "main";
    settings.token = token;
    ui.owner.value = settings.owner;
    ui.repo.value = settings.repo;
    ui.branch.value = settings.branch;
    ui.token.value = settings.token;
    if (settings.owner && settings.repo) {
      setStatus("Detected " + settings.owner + "/" + settings.repo + ". Add a token to enable commands.");
    }
  }

  function storeSettings() {
    syncSettings();
    try {
      localStorage.setItem("rka.settings", JSON.stringify({
        owner: settings.owner,
        repo: settings.repo,
        branch: settings.branch
      }));
      localStorage.setItem("rka.token", settings.token);
      setStatus("Settings saved in this browser.");
    } catch (error) {
      setStatus("Could not save settings in this browser: " + error.message);
    }
  }

  function ready() {
    syncSettings();
    if (!settings.owner || !settings.repo || !settings.token) {
      setStatus("Fill owner, repository and token, then save settings.");
      return false;
    }
    return true;
  }

  function api(path, options) {
    options = options || {};
    var headers = {
      "Authorization": "Bearer " + settings.token,
      "Accept": "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28"
    };
    var body;
    if (options.body !== undefined) {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(options.body);
    }
    return fetch("https://api.github.com" + path, {
      method: options.method || "GET",
      headers: headers,
      body: body
    }).then(function (response) {
      if (!response.ok) {
        return response.json().catch(function () { return {}; }).then(function (data) {
          throw new Error(data.message || "HTTP " + response.status);
        });
      }
      if (response.status === 204) return {};
      return response.json();
    });
  }

  function encodeBase64(text) {
    var bytes = new TextEncoder().encode(text);
    var binary = "";
    bytes.forEach(function (byte) { binary += String.fromCharCode(byte); });
    return btoa(binary);
  }

  function decodeBase64(text) {
    var binary = atob((text || "").replace(/\s/g, ""));
    var bytes = new Uint8Array(binary.length);
    for (var index = 0; index < binary.length; index += 1) bytes[index] = binary.charCodeAt(index);
    return new TextDecoder("utf-8").decode(bytes);
  }

  function repoBase() {
    return "/repos/" + encodeURIComponent(settings.owner) + "/" + encodeURIComponent(settings.repo);
  }

  function testConnection() {
    if (!ready()) return;
    setStatus("Testing connection…");
    Promise.all([
      api("/user"),
      api(repoBase()),
      api(repoBase() + "/actions/workflows/agent-run.yml")
    ])
      .then(function (results) {
        var user = results[0];
        var repo = results[1];
        setStatus("Connected as " + (user.login || "unknown") + " to " + (repo.full_name || settings.owner + "/" + settings.repo) + ".");
        if (!ui.branch.value.trim()) {
          ui.branch.value = repo.default_branch || "main";
          settings.branch = ui.branch.value;
        }
      })
      .catch(function (error) { setStatus("Connection failed: " + error.message); });
  }

  function loadTraining() {
    if (!ready()) return;
    setStatus("Loading training.json…");
    api(repoBase() + "/contents/training.json?ref=" + encodeURIComponent(settings.branch))
      .then(function (data) {
        trainingSha = data.sha || "";
        ui.training.value = decodeBase64(data.content);
        setStatus("Loaded training.json.");
      })
      .catch(function (error) { setStatus("Load failed: " + error.message); });
  }

  function saveTraining() {
    if (!ready()) return;
    var text = ui.training.value;
    try {
      JSON.parse(text);
    } catch (error) {
      setStatus("Invalid JSON: " + error.message);
      return;
    }
    setStatus("Saving training.json…");
    var body = {
      message: "chore: update training profile from frontend",
      content: encodeBase64(text),
      branch: settings.branch
    };
    if (trainingSha) body.sha = trainingSha;
    api(repoBase() + "/contents/training.json", { method: "PUT", body: body })
      .then(function () {
        setStatus("Saved. The push-triggered Agent run will start.");
        return loadTraining();
      })
      .catch(function (error) { setStatus("Save failed: " + error.message); });
  }

  function dispatch(workflow, label) {
    if (!ready()) return;
    setStatus("Starting " + label + "…");
    api(repoBase() + "/actions/workflows/" + workflow + "/dispatches", {
      method: "POST",
      body: { ref: settings.branch }
    })
      .then(function () {
        setStatus(label + " started.");
        refreshRuns();
      })
      .catch(function (error) { setStatus(label + " failed: " + error.message); });
  }

  function refreshRuns() {
    if (!ready()) return;
    setStatus("Loading workflow runs…");
    api(repoBase() + "/actions/workflows/agent-run.yml/runs?per_page=10")
      .then(function (data) {
        ui.runs.textContent = "";
        (data.workflow_runs || []).forEach(function (run) {
          var item = document.createElement("li");
          var link = node("a", null, run.id + " · " + (run.status || "") + " · " + (run.conclusion || "running"));
          link.href = run.html_url;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          item.appendChild(link);
          ui.runs.appendChild(item);
        });
        setStatus("Recent runs loaded.");
      })
      .catch(function (error) { setStatus("Could not load runs: " + error.message); });
  }

  function loadSql() {
    if (!ready()) return;
    setStatus("Loading SQL…");
    api(repoBase() + "/contents/data/collected_repos.sql?ref=" + encodeURIComponent(settings.branch))
      .then(function (data) {
        ui.sql.textContent = decodeBase64(data.content);
        setStatus("SQL loaded.");
      })
      .catch(function (error) { setStatus("Could not load SQL: " + error.message); });
  }

  document.getElementById("ctlSaveSettings").addEventListener("click", storeSettings);
  document.getElementById("ctlTest").addEventListener("click", testConnection);
  document.getElementById("ctlLoadTraining").addEventListener("click", loadTraining);
  document.getElementById("ctlSaveTraining").addEventListener("click", saveTraining);
  document.getElementById("ctlRunAgent").addEventListener("click", function () { dispatch("agent-run.yml", "Agent run"); });
  document.getElementById("ctlRunDry").addEventListener("click", function () { dispatch("dry-run.yml", "Dry run"); });
  document.getElementById("ctlRefresh").addEventListener("click", load);
  document.getElementById("ctlRefreshRuns").addEventListener("click", refreshRuns);
  document.getElementById("ctlLoadSql").addEventListener("click", loadSql);

  restoreSettings();
  load();
})();
