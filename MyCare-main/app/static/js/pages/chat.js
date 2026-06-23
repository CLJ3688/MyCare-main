const chatRoot = document.getElementById('chat-app');
if (chatRoot) {
  Vue.createApp({
    delimiters: ['[[', ']]'],
    data() {
      return {
        conversations: [],
        messages: [],
        activeConversationId: Number(chatRoot.dataset.conversationId) || null,
        draft: '',
        isSending: false,
        isHistoryLoading: false,
        sidebarOpen: false,
        recognition: null,
        isListening: false,
        speechNotice: '',
        prompts: [
          '家人行動不便，可以申請哪些長照服務？',
          '1966 長照服務要怎麼申請？',
          '需要看護、陪伴或送餐，可以怎麼安排？',
          '長照 3.0 和原本服務有什麼差異？'
        ]
      };
    },
    computed: {
      speechSupported() {
        return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
      }
    },
    methods: {
      async loadConversations() {
        this.isHistoryLoading = true;
        try {
          const response = await window.http.get('/conversations');
          this.conversations = response.data.data;
          if (this.activeConversationId) await this.openConversation(this.activeConversationId);
        } catch (error) {
          window.showError(error);
        } finally {
          this.isHistoryLoading = false;
        }
      },
      async createConversation() {
        try {
          const response = await window.http.post('/conversations', {});
          this.conversations.unshift(response.data.data);
          await this.openConversation(response.data.data.id);
        } catch (error) {
          window.showError(error);
        }
      },
      async openConversation(id) {
        try {
          const response = await window.http.get(`/conversations/${id}`);
          this.activeConversationId = id;
          this.messages = response.data.data.messages;
          this.sidebarOpen = false;
          history.replaceState({}, '', `/chat/${id}`);
          this.$nextTick(this.scrollToBottom);
        } catch (error) {
          window.showError(error);
        }
      },
      async renameConversation(item) {
        const result = await Swal.fire({
          title: '修改諮詢紀錄',
          input: 'text',
          inputValue: item.title,
          inputLabel: '紀錄名稱',
          inputAttributes: {
            maxlength: 120,
            autocapitalize: 'off',
            autocomplete: 'off'
          },
          showCancelButton: true,
          confirmButtonText: '儲存',
          cancelButtonText: '取消',
          confirmButtonColor: '#176b57',
          inputValidator: value => {
            if (!value.trim()) return '請輸入紀錄名稱';
            return null;
          }
        });
        if (!result.isConfirmed) return;

        try {
          const title = result.value.trim();
          const response = await window.http.patch(`/conversations/${item.id}`, { title });
          const updated = response.data.data;
          this.conversations = this.conversations.map(conversation =>
            conversation.id === updated.id ? updated : conversation
          );
          Swal.fire({
            icon: 'success',
            title: '已更新',
            timer: 1200,
            showConfirmButton: false
          });
        } catch (error) {
          window.showError(error);
        }
      },
      async deleteConversation(item) {
        const result = await Swal.fire({
          icon: 'warning',
          title: '刪除諮詢紀錄？',
          text: `「${item.title}」刪除後將不會出現在紀錄中。`,
          showCancelButton: true,
          confirmButtonText: '刪除',
          cancelButtonText: '取消',
          confirmButtonColor: '#b42318'
        });
        if (!result.isConfirmed) return;

        try {
          await window.http.delete(`/conversations/${item.id}`);
          this.conversations = this.conversations.filter(conversation => conversation.id !== item.id);
          if (this.activeConversationId === item.id) {
            this.activeConversationId = null;
            this.messages = [];
            history.replaceState({}, '', '/chat');
          }
          Swal.fire({
            icon: 'success',
            title: '已刪除',
            timer: 1200,
            showConfirmButton: false
          });
        } catch (error) {
          window.showError(error);
        }
      },
      async sendMessage() {
        const content = this.draft.trim();
        if (!content || this.isSending) return;
        if (!this.activeConversationId) await this.createConversation();
        this.messages.push({ id: `temp-${Date.now()}`, role: 'user', content });
        this.draft = '';
        this.isSending = true;
        this.$nextTick(this.scrollToBottom);
        try {
          const response = await window.http.post(`/conversations/${this.activeConversationId}/messages`, { content });
          this.messages.push(response.data.data.assistantMessage);
          await this.refreshHistory();
        } catch (error) {
          window.showError(error);
        } finally {
          this.isSending = false;
          this.$nextTick(this.scrollToBottom);
        }
      },
      async refreshHistory() {
        const response = await window.http.get('/conversations');
        this.conversations = response.data.data;
      },
      toggleSpeech() {
        if (this.isListening) {
          this.recognition?.stop();
          return;
        }
        const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!Recognition) return;
        this.speechNotice = '此瀏覽器不支援語音輸入，請改用文字輸入。';
        this.recognition = new Recognition();
        this.recognition.lang = 'zh-TW';
        this.recognition.interimResults = false;
        this.recognition.continuous = false;
        this.recognition.onstart = () => {
          this.isListening = true;
          this.speechNotice = '正在聆聽，請說出你的長照問題。';
        };
        this.recognition.onresult = event => {
          this.draft = event.results[0][0].transcript;
          this.speechNotice = '已轉成文字，確認後可送出。';
        };
        this.recognition.onerror = () => {
          this.speechNotice = '語音輸入失敗，請改用文字輸入。';
        };
        this.recognition.onend = () => { this.isListening = false; };
        this.recognition.start();
      },
      scrollToBottom() {
        if (this.$refs.messageList) this.$refs.messageList.scrollTop = this.$refs.messageList.scrollHeight;
      },
      formatAssistantContent(content) {
        return String(content || '')
          .split('\n')
          .map(line => line.trim())
          .filter(Boolean)
          .map(line => {
            if (/^\d+\.\s+/.test(line)) return { type: 'item', text: line };
            const isHeading = line.length <= 18 && !/[。！？.!?]$/.test(line);
            return { type: isHeading ? 'heading' : 'paragraph', text: line };
          });
      },
      formatDate(value) {
        return new Intl.DateTimeFormat('zh-TW', { month: 'numeric', day: 'numeric' }).format(new Date(value));
      }
    },
    mounted() {
      this.loadConversations();
    }
  }).mount(chatRoot);
}
