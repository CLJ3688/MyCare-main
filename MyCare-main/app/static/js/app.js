document.getElementById('logout-button')?.addEventListener('click', async () => {
  try {
    await window.http.post('/auth/logout');
    location.href = '/';
  } catch (error) {
    window.showError(error);
  }
});

