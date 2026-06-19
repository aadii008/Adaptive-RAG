import {
  Component,
  EventEmitter,
  inject,
  Input,
  OnInit,
  Output,
  signal,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { RagApiService } from '../../services/rag-api.service';
import { ChatSession } from '../../models/message.model';

@Component({
  selector: 'app-sessions',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './sessions.component.html',
  styleUrl: './sessions.component.css',
})
export class SessionsComponent implements OnInit {
  @Input() activeId = '';
  @Output() switch = new EventEmitter<string>();
  @Output() newChat = new EventEmitter<void>();

  private api = inject(RagApiService);
  sessions = signal<ChatSession[]>([]);

  ngOnInit(): void {
    this.refresh();
  }

  refresh(): void {
    this.api.listSessions().subscribe({
      next: (res) => this.sessions.set(res.sessions || []),
      error: () => this.sessions.set([]),
    });
  }

  onSwitch(id: string): void {
    if (id !== this.activeId) this.switch.emit(id);
  }

  onNewChat(): void {
    this.newChat.emit();
  }

  onDelete(id: string, event: Event): void {
    event.stopPropagation();
    if (!confirm('Delete this conversation?')) return;
    this.api.clearSession(id).subscribe({
      next: () => {
        this.refresh();
        if (id === this.activeId) this.newChat.emit();
      },
    });
  }

  relativeTime(iso: string): string {
    if (!iso) return '';
    const diff = Date.now() - new Date(iso).getTime();
    const mins = Math.floor(diff / 60_000);
    const hrs = Math.floor(diff / 3_600_000);
    const days = Math.floor(diff / 86_400_000);
    if (mins < 1) return 'just now';
    if (mins < 60) return `${mins}m ago`;
    if (hrs < 24) return `${hrs}h ago`;
    if (days < 7) return `${days}d ago`;
    return new Date(iso).toLocaleDateString();
  }
}