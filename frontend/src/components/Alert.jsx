export default function Alert({ type = "error", children }) {
  return (
    <div className={`alert ${type}`} role={type === "error" ? "alert" : "status"}>
      {children}
    </div>
  );
}
