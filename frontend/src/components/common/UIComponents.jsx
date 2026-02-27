import clsx from 'clsx';

export function Spinner({ size = 'md', className = '' }) {
    const sizes = { sm: 'w-4 h-4', md: 'w-6 h-6', lg: 'w-8 h-8' };
    return (
        <svg className={clsx('animate-spin text-brand-400', sizes[size], className)} fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
    );
}

export function EmptyState({ icon: Icon, title, description, action }) {
    return (
        <div className="flex flex-col items-center justify-center py-20 text-center animate-fade-in">
            {Icon && (
                <div className="w-16 h-16 rounded-2xl bg-white/5 flex items-center justify-center mb-4">
                    <Icon className="w-8 h-8 text-surface-200/40" />
                </div>
            )}
            <h3 className="text-lg font-semibold text-surface-200/80 mb-1">{title}</h3>
            {description && <p className="text-sm text-surface-200/50 max-w-md">{description}</p>}
            {action && <div className="mt-4">{action}</div>}
        </div>
    );
}

export function StatusBadge({ status }) {
    const styles = {
        new: 'badge-indigo',
        analyzed: 'badge-green',
        content_ready: 'badge-amber',
        published: 'badge-green',
        archived: 'badge-rose',
    };
    return <span className={styles[status] || 'badge-indigo'}>{status?.replace('_', ' ')}</span>;
}

export function TypeBadge({ type }) {
    const colors = {
        paper: 'bg-blue-500/20 text-blue-300 border-blue-500/30',
        tool: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30',
        model: 'bg-purple-500/20 text-purple-300 border-purple-500/30',
        dataset: 'bg-amber-500/20 text-amber-300 border-amber-500/30',
        framework: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30',
        article: 'bg-pink-500/20 text-pink-300 border-pink-500/30',
        other: 'bg-gray-500/20 text-gray-300 border-gray-500/30',
    };
    return <span className={clsx('badge border', colors[type] || colors.other)}>{type}</span>;
}
