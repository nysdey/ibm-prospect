import logoSrc from '../../assets/logo.png'
import styles from './TopNav.module.css'

export default function TopNav() {
  return (
    <nav className={styles.nav}>
      {/* Logo */}
      <div className={styles.logoArea}>
        <img src={logoSrc} alt="IBM" className={styles.logoImg} />
      </div>

      {/* Product name */}
      <span className={styles.productName}>IBM Prospect</span>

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
