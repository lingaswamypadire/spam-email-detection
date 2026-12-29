export function StatCard({ label, value, helper, icon: Icon, variant = 'default' }) {
  return (
    <article className="card stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <span className={`stat-icon ${variant}`} aria-hidden="true">
          <Icon size={18} />
        </span>
      </div>
      <p className="stat-value">{value}</p>
      {helper && <p className="stat-helper">{helper}</p>}
    </article>
  );
}
