import { inject, Injectable, PLATFORM_ID, signal } from '@angular/core';
import { isPlatformBrowser } from '@angular/common';
import { v4 as uuid } from 'uuid';

@Injectable({ providedIn: 'root' })
export class SessionService {
  private readonly KEY = 'rag_demo_session_id';
  private platformId = inject(PLATFORM_ID);
  private isBrowser = isPlatformBrowser(this.platformId);

  sessionId = signal<string>(this.load());

  private load(): string {
    if (!this.isBrowser) return uuid();
    let id = localStorage.getItem(this.KEY);
    if (!id) {
      id = uuid();
      localStorage.setItem(this.KEY, id);
    }
    return id;
  }

  switchTo(id: string): void {
    if (this.isBrowser) localStorage.setItem(this.KEY, id);
    this.sessionId.set(id);
  }

  reset(): string {
    const id = uuid();
    if (this.isBrowser) localStorage.setItem(this.KEY, id);
    this.sessionId.set(id);
    return id;
  }
}