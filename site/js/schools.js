// School data, fetched once per page. A failed load is not kept, so the next call tries again.
window.SCA = window.SCA || {};

(function () {
  var cache = null;
  SCA.loadSchools = function () {
    if (!cache) {
      cache = fetch("data/schools.json").then(function (r) {
        if (!r.ok) throw new Error("schools.json: HTTP " + r.status);
        return r.json();
      }).catch(function (err) {
        cache = null;
        throw err;
      });
    }
    return cache;
  };

  // Runs use(schools), or shows #load-error when the data cannot be loaded.
  SCA.withSchools = function (use) {
    var error = document.getElementById("load-error");
    SCA.loadSchools().then(function (schools) {
      error.hidden = true;
      use(schools);
    }, function () { error.hidden = false; });
  };
})();
