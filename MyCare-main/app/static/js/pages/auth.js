const authRoot = document.getElementById('auth-app');
if (authRoot) {
  Vue.createApp({
    delimiters: ['[[', ']]'],
    data() {
      return {
        mode: authRoot.dataset.mode,
        isLoading: false,
        errors: {},
        form: {
          displayName: '',
          email: '',
          password: '',
          confirmPassword: '',
          phone: '',
          privacyConsent: false
        }
      };
    },
    methods: {
      async submit() {
        if (this.isLoading) return;
        this.errors = {};
        if (this.mode === 'register') {
          if (this.form.password !== this.form.confirmPassword) {
            this.errors.confirmPassword = ['兩次輸入的密碼不一致。'];
          }
          if (!this.form.privacyConsent) {
            this.errors.privacyConsent = ['請先閱讀並同意隱私權政策與使用條款。'];
          }
          if (Object.keys(this.errors).length) return;
        }
        this.isLoading = true;
        try {
          if (this.mode === 'register') {
            await window.http.post('/auth/register', this.form);
            await window.http.post('/auth/login', { email: this.form.email, password: this.form.password });
          } else {
            await window.http.post('/auth/login', { email: this.form.email, password: this.form.password });
          }
          location.href = '/chat';
        } catch (error) {
          this.errors = error.response?.data?.errors || {};
          if (!Object.keys(this.errors).length) window.showError(error);
        } finally {
          this.isLoading = false;
        }
      }
    }
  }).mount(authRoot);
}
