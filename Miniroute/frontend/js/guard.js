(function () {
    const token = sessionStorage.getItem('token_user');
    if (!token) {
        window.location.href = "connexion.html";
    }
})();
