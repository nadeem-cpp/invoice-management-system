import { useRef } from "react";
import { MdImage } from "react-icons/md";

type Props = { logo: string; setLogo: (logo: string) => void };

// Reads the chosen image as a base64 data URL (stored on the company and used in PDFs).
export default function LogoUpload({ logo, setLogo }: Props) {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleImageUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => setLogo(reader.result as string);
    reader.readAsDataURL(file);
  };

  const handleRemove = () => {
    setLogo("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  return (
    <div className="flex items-center gap-5">
      <div className="flex h-24 w-24 shrink-0 items-center justify-center overflow-hidden rounded-2xl border border-dashed border-line bg-raised">
        {logo ? <img src={logo} alt="Company logo" className="h-full w-full bg-white object-contain p-1" /> : <MdImage className="text-4xl text-ink-subtle" />}
      </div>
      <div>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-secondary" onClick={() => fileInputRef.current?.click()}>
            {logo ? "Change logo" : "Upload logo"}
          </button>
          {logo && (
            <button type="button" className="btn-ghost text-danger hover:bg-danger/10" onClick={handleRemove}>
              Remove
            </button>
          )}
        </div>
        <p className="mt-2 text-sm text-ink-subtle">PNG or JPG. Shown in the sidebar and on invoice PDFs.</p>
      </div>
      <input ref={fileInputRef} type="file" accept="image/png,image/jpeg" className="hidden" onChange={handleImageUpload} />
    </div>
  );
}
