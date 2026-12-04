import { type AlgorithmSelectorProps } from "../../types";

export default function AlgorithmSelector({
  algorithm,
  onChange,
}: AlgorithmSelectorProps) {
  return (
    <fieldset
      role="radiogroup"
      aria-labelledby="algorithmLabel"
      className="form-control mb-4"
    >
      <div className="label">
        <span id="algorithmLabel" className="label-text font-semibold mb-1">
          Algorithm
        </span>
      </div>
      <div className="flex flex-col gap-2">
        <label className="flex items-center gap-2 cursor-pointer">
          <input
            required
            type="radio"
            name="algorithm"
            className="radio radio-primary"
            checked={algorithm === "linear"}
            onChange={() => onChange("linear")}
          />
          <span className="label-text">Linear: mz + offset</span>
        </label>
        <label className="flex items-center gap-2 cursor-pointer">
          <input
            required
            type="radio"
            name="algorithm"
            className="radio radio-primary"
            checked={algorithm === "inverse"}
            onChange={() => onChange("inverse")}
          />
          <span className="label-text">Inverse: scale / (mz + shift)</span>
        </label>
        <label className="flex items-center gap-2 cursor-pointer">
          <input
            required
            type="radio"
            name="algorithm"
            className="radio radio-primary"
            checked={algorithm === "modulo"}
            onChange={() => onChange("modulo")}
          />
          <span className="label-text">
            Modulo: ((mz * factor) % modulus) + base
          </span>
        </label>
      </div>
    </fieldset>
  );
}
