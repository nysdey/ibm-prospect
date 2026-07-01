import styles from './TopNav.module.css'

export default function TopNav() {
  return (
    <nav className={styles.nav}>
      {/* Logo */}
      <div className={styles.logoArea}>
        <div className={styles.logoPlaceholder}>your logo</div>
      </div>

      {/* Product name */}
      <span className={styles.productName}>Prospect Intelligence</span>

      {/* Right side */}
      <div className={styles.right}>
        <button className={styles.iconBtn} title="Help">?</button>
        <button className={styles.iconBtn} title="Notifications">🔔</button>
        <button className={styles.userChip}>
          <div className={styles.avatar}>SC</div>
          <span>Sydney Chin</span>
        </button>
      </div>
    </nav>
  )
}
