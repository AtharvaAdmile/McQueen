import { NavLink } from 'react-router-dom';
import { LayoutDashboard, PenTool, Settings, Zap, Search } from 'lucide-react';
import clsx from 'clsx';

const NAV_ITEMS = [
    { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
    { to: '/content', icon: PenTool, label: 'Content Pipeline' },
    { to: '/settings', icon: Settings, label: 'Settings' },
];

export default function Sidebar() {
    return (
        <aside className="w-64 h-screen bg-surface-800/50 backdrop-blur-xl border-r border-white/5 flex flex-col">
            {/* Logo */}
            <div className="px-6 py-5 border-b border-white/5">
                <div className="flex items-center gap-3">
                    <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-brand-500 to-purple-600 flex items-center justify-center shadow-lg shadow-brand-500/25">
                        <Zap className="w-5 h-5 text-white" />
                    </div>
                    <div>
                        <h1 className="font-bold text-base tracking-tight">McQueen</h1>
                        <p className="text-[10px] text-surface-200/60 uppercase tracking-widest">Research Hub</p>
                    </div>
                </div>
            </div>

            {/* Nav */}
            <nav className="flex-1 px-3 py-4 space-y-1">
                {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
                    <NavLink
                        key={to}
                        to={to}
                        end={to === '/'}
                        className={({ isActive }) =>
                            clsx(
                                'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200',
                                isActive
                                    ? 'bg-brand-600/20 text-brand-300 shadow-sm'
                                    : 'text-surface-200/70 hover:text-white hover:bg-white/5'
                            )
                        }
                    >
                        <Icon className="w-[18px] h-[18px]" />
                        {label}
                    </NavLink>
                ))}
            </nav>

            {/* Footer */}
            <div className="px-4 py-4 border-t border-white/5">
                <div className="glass-card p-3">
                    <p className="text-[11px] text-surface-200/50 mb-1">Powered by</p>
                    <p className="text-xs font-medium text-brand-400">NVIDIA NIM API</p>
                </div>
            </div>
        </aside>
    );
}
