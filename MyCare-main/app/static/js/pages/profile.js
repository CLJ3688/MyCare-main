const profileRoot = document.getElementById('profile-app');
if (profileRoot) {
  Vue.createApp({
    delimiters: ['[[', ']]'],
    data() {
      return {
        profile: { displayName: '', email: '', phone: '' },
        passwordForm: { currentPassword: '', newPassword: '', confirmPassword: '' },
        isSaving: false,
        isChangingPassword: false
      };
    },
    methods: {
      async load() {
        const response = await window.http.get('/profile');
        this.profile = response.data.data;
      },
      async save() {
        this.isSaving = true;
        try {
          const response = await window.http.patch('/profile', this.profile);
          this.profile = response.data.data;
          await Swal.fire({ icon: 'success', title: '已儲存', confirmButtonColor: '#14747b' });
        } catch (error) {
          window.showError(error);
        } finally {
          this.isSaving = false;
        }
      },
      async exportData() {
        try {
          const response = await window.http.post('/profile/export');
          const blob = new Blob([JSON.stringify(response.data.data, null, 2)], { type: 'application/json' });
          const link = document.createElement('a');
          link.href = URL.createObjectURL(blob);
          link.download = 'mycare-data.json';
          link.click();
          URL.revokeObjectURL(link.href);
        } catch (error) {
          window.showError(error);
        }
      },
      async changePassword() {
        this.isChangingPassword = true;
        try {
          await window.http.patch('/profile/password', this.passwordForm);
          this.passwordForm = { currentPassword: '', newPassword: '', confirmPassword: '' };
          await Swal.fire({ icon: 'success', title: '密碼已更新', confirmButtonColor: '#14747b' });
        } catch (error) {
          window.showError(error);
        } finally {
          this.isChangingPassword = false;
        }
      }
    },
    mounted() { this.load(); }
  }).mount(profileRoot);
}
