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

      {/* Search */}
      <div className={styles.searchWrap}>
        <svg className={styles.searchIcon} viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
          <circle cx="6.5" cy="6.5" r="5" stroke="currentColor" strokeWidth="1.5"/>
          <path d="M10.5 10.5L14 14" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
        </svg>
        <input className={styles.searchInput} type="text" placeholder="Search accounts, contacts..." />
      </div>

      {/* Right side */}
      <div className={styles.right}>
        <button className={styles.iconBtn} title="Help">?</button>
        <button className={styles.userChip}>
          <div className={styles.avatar}>SC</div>
          <span>Sydney Chin</span>
        </button>
      </div>
    </nav>
  )
}
