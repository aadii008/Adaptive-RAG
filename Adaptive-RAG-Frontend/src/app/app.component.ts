import { Component, inject, OnInit, signal, ViewChild } from '@angular/core';
import { HeaderComponent } from './components/header/header.component';
import { UploadComponent } from './components/upload/upload.component';
import { SessionsComponent } from './components/sessions/sessions.component';
import { ChatWindowComponent } from './components/chat-window/chat-window.component';
import { ChatInputComponent } from './components/chat-input/chat-input.component';
import { RagApiService } from './services/rag-api.service';
import { SessionService } from './services/session.service';
import { ChatMessage } from './models/message.model';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    HeaderComponent,
    UploadComponent,
    SessionsComponent,
    ChatWindowComponent,
    ChatInputComponent,
  ],
  templateUrl: './app.component.html',
  styleUrl: './app.component.css',
})
export class AppComponent implements OnInit {
  private api = inject(RagApiService);
  session = inject(SessionService);

  @ViewChild(SessionsComponent) sessionsList?: SessionsComponent;

  messages = signal<ChatMessage[]>([]);
  loading = signal(false);
  showUpload = signal(false);   // 👈 NEW — controls modal

  ngOnInit(): void {
    this.loadHistory();
  }

  private loadHistory(): void {
    this.api.getHistory(this.session.sessionId()).subscribe({
      next: (res) => {
        const past: ChatMessage[] = (res.messages || []).map((m: any) => ({
          role: m.role,
          text: this.extractText({ result: m.text }),
          timestamp: new Date(),
        }));
        this.messages.set(past);
      },
      error: () => this.messages.set([]),
    });
  }

  onSwitchSession(id: string): void {
    this.session.switchTo(id);
    this.loadHistory();
  }

  onNewChat(): void {
    this.session.reset();
    this.messages.set([]);
  }

  onSend(text: string) {
    this.messages.update((m) => [
      ...m,
      { role: 'user', text, timestamp: new Date() },
    ]);
    this.loading.set(true);

    this.api.query(text, this.session.sessionId()).subscribe({
      next: (res: any) => {
        const answerText = this.extractText(res);
        this.messages.update((m) => [
          ...m,
          { role: 'bot', text: answerText, timestamp: new Date() },
        ]);
        this.loading.set(false);
        this.sessionsList?.refresh();
      },
      error: (err) => {
        const errText =
          typeof err?.error?.detail === 'string'
            ? err.error.detail
            : err?.message ?? 'Unknown error';
        this.messages.update((m) => [
          ...m,
          {
            role: 'bot',
            text: `❌ ${errText}`,
            timestamp: new Date(),
            error: true,
          },
        ]);
        this.loading.set(false);
      },
    });
  }

  private extractText(res: any): string {
    if (!res) return '(empty response)';
    const r = res.result ?? res;
    if (typeof r === 'string') return r;

    let content = r?.content ?? r?.kwargs?.content ?? r;
    if (Array.isArray(content)) {
      content = content
        .map((p: any) => (typeof p === 'string' ? p : p?.text ?? ''))
        .join('');
    }
    if (typeof content === 'string' && content.trim()) return content;
    return JSON.stringify(r, null, 2);
  }
}