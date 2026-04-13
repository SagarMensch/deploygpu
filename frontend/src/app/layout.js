import './globals.css';

export const metadata = {
  title: 'PharmaOps Intelligence | AI-Powered GMP Compliance',
  description: 'AI-Powered Deviation, CAPA & GMP Audit Intelligence for Pharmaceutical Manufacturing. 100% On-Premise.',
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <div className="app-layout">
          <Sidebar />
          <div className="main-content">
            <Header />
            {children}
          </div>
        </div>
      </body>
    </html>
  );
}

function Sidebar() {
  const navItems = [
    { href: '/', label: 'Dashboard', icon: 'M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6' },
    { href: '/chat', label: 'Deviation Q&A', icon: 'M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z' },
    { href: '/capa', label: 'CAPA Drafting', icon: 'M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z' },
    { href: '/documents', label: 'Documents', icon: 'M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12' },
    { href: '/audit', label: 'Audit Briefing', icon: 'M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z' },
  ];

  return (
    <nav className="sidebar">
      <div className="sidebar-logo">
        <h1>PharmaOps Intelligence</h1>
        <p>On-Premise AI Platform</p>
      </div>
      <div className="sidebar-nav">
        {navItems.map((item) => (
          <a key={item.href} href={item.href} className="nav-item">
            <svg className="nav-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d={item.icon} />
            </svg>
            {item.label}
          </a>
        ))}
      </div>
      <div className="sidebar-footer">
        <div className="system-status">
          <span className="status-dot"></span>
          <span>System Online | Qwen3-14B</span>
        </div>
      </div>
    </nav>
  );
}

function Header() {
  return (
    <header className="header">
      <div className="header-left">
        <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
          Mankind Pharma -- Quality Intelligence
        </span>
      </div>
      <div className="header-right">
        <span className="header-badge badge-online">On-Premise</span>
        <span className="header-badge badge-mock">LLM: Qwen3-14B</span>
      </div>
    </header>
  );
}
