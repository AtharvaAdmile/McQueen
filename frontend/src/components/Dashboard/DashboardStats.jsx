import { BarChart3, FileText, Layers, TrendingUp } from 'lucide-react';

export default function DashboardStats({ data }) {
    const total = data?.total || 0;

    const stats = [
        { label: 'Total Resources', value: total, icon: Layers, color: 'from-brand-500 to-purple-600' },
        { label: 'Papers', value: data?.items?.filter((r) => r.resource_type === 'paper').length || 0, icon: FileText, color: 'from-blue-500 to-cyan-500' },
        { label: 'Tools & Models', value: data?.items?.filter((r) => ['tool', 'model', 'framework'].includes(r.resource_type)).length || 0, icon: BarChart3, color: 'from-emerald-500 to-teal-500' },
        { label: 'Analyzed', value: data?.items?.filter((r) => r.status !== 'new').length || 0, icon: TrendingUp, color: 'from-amber-500 to-orange-500' },
    ];

    return (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
            {stats.map(({ label, value, icon: Icon, color }) => (
                <div key={label} className="glass-card p-4 animate-slide-up">
                    <div className="flex items-center justify-between mb-2">
                        <span className="text-xs font-medium text-surface-200/50 uppercase tracking-wide">{label}</span>
                        <div className={`w-8 h-8 rounded-lg bg-gradient-to-br ${color} flex items-center justify-center shadow-lg`}>
                            <Icon className="w-4 h-4 text-white" />
                        </div>
                    </div>
                    <p className="text-2xl font-bold">{value}</p>
                </div>
            ))}
        </div>
    );
}
