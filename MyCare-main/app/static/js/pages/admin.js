const adminRoot = document.getElementById('admin-app');
if (adminRoot) {
  Vue.createApp({
    delimiters: ['[[', ']]'],
    data() {
      return {
        metrics: {},
        selectedMetric: 'knowledge',
        detail: {},
        knowledge: [],
        selectedKnowledge: null,
        knowledgeQuery: '',
        filterStatus: '',
        isLoading: false,
        isSaving: false,
        form: this.emptyForm()
      };
    },
    computed: {
      cards() {
        return [
          { key: 'users', label: '使用者', value: this.metrics.userCount },
          { key: 'conversations', label: '諮詢紀錄', value: this.metrics.conversationCount },
          { key: 'unanswered', label: '待確認', value: this.metrics.unansweredCount },
          { key: 'navigation', label: '導覽事件', value: this.metrics.navigationCount },
          { key: 'feedback', label: '回饋', value: this.metrics.feedbackCount },
          { key: 'knowledge', label: '知識庫', value: this.metrics.knowledgeCount }
        ].map(card => ({ ...card, value: card.value ?? '-' }));
      },
      filteredKnowledge() {
        const query = this.knowledgeQuery.trim().toLowerCase();
        return this.knowledge.filter(item => {
          const matchesStatus = !this.filterStatus || item.status === this.filterStatus;
          const text = `${item.topic} ${item.title} ${item.sourceName}`.toLowerCase();
          return matchesStatus && (!query || text.includes(query));
        });
      },
      knowledgeStatusBars() {
        const labels = { published: '已發布', draft: '草稿', archived: '已封存' };
        const counts = { published: 0, draft: 0, archived: 0 };
        this.knowledge.forEach(item => { counts[item.status] = (counts[item.status] || 0) + 1; });
        const max = Math.max(...Object.values(counts), 1);
        return Object.entries(counts).map(([status, count]) => ({
          status,
          count,
          label: labels[status],
          percent: Math.max(8, Math.round((count / max) * 100))
        }));
      }
    },
    methods: {
      emptyForm() {
        return {
          id: null,
          topic: '',
          slug: '',
          title: '',
          content: '',
          sourceName: '',
          sourceUrl: '',
          issuingAuthority: '衛生福利部',
          effectiveFrom: new Date().toISOString().slice(0, 10),
          status: 'published'
        };
      },
      async loadAll() {
        this.isLoading = true;
        try {
          await this.loadDashboard();
          if (this.selectedMetric === 'knowledge') await this.loadKnowledge();
          await this.selectMetric(this.selectedMetric);
        } finally {
          this.isLoading = false;
        }
      },
      async loadDashboard() {
        try {
          const response = await window.http.get('/admin/dashboard');
          this.metrics = response.data.data;
        } catch (error) {
          window.showError(error);
        }
      },
      async selectMetric(key) {
        this.selectedMetric = key;
        if (key === 'knowledge' && this.knowledge.length === 0) await this.loadKnowledge();
        if (key !== 'knowledge') {
          this.selectedKnowledge = null;
          this.form = this.emptyForm();
        }
        try {
          const response = await window.http.get(`/admin/dashboard/details/${key}`);
          this.detail = response.data.data;
        } catch (error) {
          window.showError(error);
        }
      },
      async loadKnowledge() {
        try {
          const response = await window.http.get('/admin/knowledge');
          this.knowledge = response.data.data;
          if (!this.selectedKnowledge && this.knowledge.length) {
            await this.openKnowledge(this.knowledge[0].id);
          }
        } catch (error) {
          window.showError(error);
        }
      },
      async openKnowledge(id) {
        try {
          const response = await window.http.get(`/admin/knowledge/${id}`);
          const item = response.data.data;
          this.selectedKnowledge = item;
          this.form = {
            id: item.id,
            topic: item.topic,
            slug: item.slug,
            title: item.title,
            content: item.content || '',
            sourceName: item.sourceName || '',
            sourceUrl: item.sourceUrl || '',
            issuingAuthority: item.issuingAuthority || '衛生福利部',
            effectiveFrom: item.effectiveFrom || new Date().toISOString().slice(0, 10),
            status: item.status || 'published'
          };
        } catch (error) {
          window.showError(error);
        }
      },
      startCreateKnowledge() {
        this.selectedKnowledge = null;
        this.form = this.emptyForm();
      },
      async saveKnowledge() {
        this.isSaving = true;
        const payload = { ...this.form };
        delete payload.id;
        try {
          const request = this.form.id
            ? window.http.patch(`/admin/knowledge/${this.form.id}`, payload)
            : window.http.post('/admin/knowledge', payload);
          const response = await request;
          await this.loadDashboard();
          await this.loadKnowledge();
          await this.openKnowledge(response.data.data.id);
          Swal.fire({
            icon: 'success',
            title: '知識庫已更新',
            timer: 1200,
            showConfirmButton: false
          });
        } catch (error) {
          window.showError(error);
        } finally {
          this.isSaving = false;
        }
      },
      statusLabel(status) {
        return { published: '已發布', draft: '草稿', archived: '已封存' }[status] || status;
      },
      formatCell(value) {
        if (typeof value !== 'string') return value;
        if (/^\d{4}-\d{2}-\d{2}T/.test(value)) {
          return new Intl.DateTimeFormat('zh-TW', {
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit'
          }).format(new Date(value));
        }
        return value;
      }
    },
    mounted() {
      this.loadAll();
    }
  }).mount(adminRoot);
}
