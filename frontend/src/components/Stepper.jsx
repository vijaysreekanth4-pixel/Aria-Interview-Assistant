// Resume → Role → Interview → Feedback
const STEPS = ["Resume", "Role", "Interview", "Feedback"];
export default function Stepper({ step }) {
  return (
    <ol className="stepper" aria-label="Progress">
      {STEPS.map((s, i) => (
        <li key={s} className={i + 1 === step ? "on" : i + 1 < step ? "done" : ""} aria-current={i + 1 === step ? "step" : undefined}>
          <span className="num">{i + 1 < step ? "✓" : i + 1}</span><span className="lbl">{s}</span>
        </li>
      ))}
    </ol>
  );
}
