import { Link } from "react-router";
import { useAuth } from "../auth/AuthContext";
import { ArrowIcon, DumbbellIcon, GroupIcon, LeafIcon, TargetIcon } from "../components/Icons";

const photos = import.meta.glob("../assets/obiekt.{jpg,jpeg,png,webp}", { eager: true, import: "default" });
const PHOTO = Object.values(photos)[0];

const ZONES = [
  {
    icon: DumbbellIcon,
    title: "Strefa siłowa",
    text: "Wolne ciężary, stojaki i maszyny, na których zbudujesz siłę od zera albo pobijesz kolejny rekord.",
  },
  {
    icon: GroupIcon,
    title: "Sala zajęć grupowych",
    text: "Joga, stretching, trening obwodowy i więcej. Energia grupy niesie dalej, niż myślisz.",
  },
  {
    icon: TargetIcon,
    title: "Treningi personalne",
    text: "Sesje jeden na jeden, dopasowane do Twojego celu, tempa i poziomu. Bez zgadywania, z planem.",
  },
  {
    icon: LeafIcon,
    title: "Strefa regeneracji",
    text: "Miejsce na rozciąganie, rolowanie i chwilę oddechu, bo forma rośnie także między treningami.",
  },
];

const STEPS = [
  { title: "Załóż konto", text: "Wystarczy e-mail i hasło. Zajmie Ci to mniej czasu niż rozgrzewka.", to: "/register", guestOnly: true },
  { title: "Wybierz karnet", text: "Ilościowy na luźniejszy rytm albo czasowy dla tych, którzy chcą bywać często.", to: "/offer" },
  { title: "Zapisz się na zajęcia", text: "Sprawdź kalendarz, wybierz termin i zarezerwuj miejsce jednym kliknięciem.", to: "/schedule" },
];

function HeroVisual() {
  if (PHOTO) {
    return (
      <div className="hero-visual photo">
        <img src={PHOTO} alt="Wnętrze studia Vistula Fitness" />
      </div>
    );
  }
  return (
    <div className="hero-visual" aria-hidden="true">
      <div className="orb orb-a" />
      <div className="orb orb-b" />
      <div className="grid-lines" />
      <div className="barbell">
        <span className="plate big" />
        <span className="plate small" />
        <span className="bar" />
        <span className="plate small" />
        <span className="plate big" />
      </div>
      <div className="floating-tag tag-a">Siła</div>
      <div className="floating-tag tag-b">Energia</div>
      <div className="floating-tag tag-c">Regeneracja</div>
    </div>
  );
}

export default function HomePage() {
  const { loggedIn } = useAuth();
  const steps = STEPS.filter(step => !(step.guestOnly && loggedIn));

  return (
    <div className="home">
      <section className="hero">
        <div className="hero-inner">
          <div className="hero-copy">
            <span className="eyebrow light">Studio fitness i treningi personalne</span>
            <h1>
              Trenuj mocniej.
              <br />
              <span>Czuj się lepiej.</span>
            </h1>
            <p>
              Vistula Fitness to miejsce dla ludzi, którzy chcą więcej. Przestronna przestrzeń, nowoczesny sprzęt i zajęcia, po których wychodzisz z uśmiechem, nawet jeśli nogi mówią co innego.
            </p>
            <div className="hero-actions">
              <Link className="btn primary large" to="/schedule">
                Zobacz kalendarz <ArrowIcon />
              </Link>
              <Link className="btn ghost large" to="/offer">
                Wybierz karnet
              </Link>
            </div>
          </div>
          <HeroVisual />
        </div>
      </section>

      <section className="section">
        <div className="section-inner">
          <div className="page-head centered">
            <span className="eyebrow">Nasz obiekt</span>
            <h2>Jedno miejsce. Wszystko, czego potrzebujesz.</h2>
            <p className="lead">
              Zaprojektowaliśmy studio tak, żeby każdy trening był po prostu przyjemnością: od pierwszej serii po ostatni oddech na macie.
            </p>
          </div>
          <div className="zones">
            {ZONES.map(({ icon: Icon, title, text }) => (
              <article key={title} className="zone">
                <span className="zone-icon">
                  <Icon />
                </span>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="section muted">
        <div className="section-inner">
          <div className="page-head centered">
            <span className="eyebrow">Jak zacząć</span>
            <h2>Od zera do pierwszego treningu w kilka minut</h2>
          </div>
          <ol className="steps">
            {steps.map((step, index) => (
              <li key={step.title}>
                <Link to={step.to} className="step">
                  <span className="step-number">{index + 1}</span>
                  <h3>{step.title}</h3>
                  <p>{step.text}</p>
                </Link>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="cta-band">
        <div className="section-inner">
          <h2>Gotowy na pierwszy trening?</h2>
          <p>Najtrudniejszy jest pierwszy krok. Resztą zajmiemy się razem.</p>
          <Link className="btn light large" to={loggedIn ? "/schedule" : "/register"}>
            {loggedIn ? "Przejdź do kalendarza" : "Załóż konto"} <ArrowIcon />
          </Link>
        </div>
      </section>
    </div>
  );
}
