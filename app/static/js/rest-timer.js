// Rest timer on the workout page. It starts when the number of logged sets goes up
// (the page reloads after each "Log set"), counts up, and turns green at the chosen target.
// Everything stays in the browser: sessionStorage for the running timer, localStorage for the target.
(function () {
  var box = document.getElementById("rest-timer");
  if (!box) return;

  var key = "liftlog-rest-" + box.dataset.workout;
  var sets = Number(box.dataset.sets);
  var clock = box.querySelector(".rest-clock");
  var status = box.querySelector(".rest-status");
  var picker = box.querySelector("select");

  function load() {
    try { return JSON.parse(sessionStorage.getItem(key)) || { count: sets, started: null }; }
    catch (e) { return { count: sets, started: null }; }
  }
  function save() { sessionStorage.setItem(key, JSON.stringify(state)); }

  var state = load();
  if (sets > state.count) state.started = Date.now();  // a new set was just logged
  state.count = sets;
  save();
  if (!state.started) return;

  picker.value = localStorage.getItem("liftlog-rest-target") || "90";
  picker.addEventListener("change", function () {
    localStorage.setItem("liftlog-rest-target", picker.value);
    notified = false;
    tick();
  });
  box.querySelector("button").addEventListener("click", function () {
    state.started = null;
    save();
    box.hidden = true;
    clearInterval(timer);
  });

  var notified = false;
  function tick() {
    var seconds = Math.max(0, Math.floor((Date.now() - state.started) / 1000));
    var minutes = Math.floor(seconds / 60);
    clock.textContent = minutes + ":" + String(seconds % 60).padStart(2, "0");
    var ready = seconds >= Number(picker.value);
    box.classList.toggle("rest-ready", ready);
    status.textContent = ready ? "Rest done" : "Resting";
    if (ready && !notified) {
      notified = true;
      if (navigator.vibrate) navigator.vibrate(200);
    }
  }
  box.hidden = false;
  tick();
  var timer = setInterval(tick, 1000);
})();
