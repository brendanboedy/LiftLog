// Shows that a suggestion is loading (the model can take a while) and stops a second click.
(function () {
  var form = document.getElementById("suggest-form");
  if (!form) return;
  form.addEventListener("submit", function () {
    var button = document.getElementById("suggest-button");
    button.disabled = true;
    button.textContent = "Thinking...";
    document.getElementById("suggest-status").hidden = false;
  });
})();
