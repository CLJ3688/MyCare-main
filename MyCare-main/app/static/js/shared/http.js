(function () {
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || '';
  window.http = axios.create({
    baseURL: '/api/v1',
    timeout: 20000,
    headers: { 'X-CSRFToken': csrfToken }
  });

  window.http.interceptors.response.use(
    response => response,
    error => {
      if (error.response?.status === 401 && !location.pathname.startsWith('/login')) {
        location.href = '/login';
      }
      return Promise.reject(error);
    }
  );

  window.showError = function (error, fallback = '操作失敗，請稍後再試') {
    const message = error.response?.data?.message || fallback;
    return Swal.fire({
      icon: 'error',
      title: '無法完成操作',
      text: message,
      confirmButtonColor: '#176b57'
    });
  };
})();
