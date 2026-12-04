import { readFile } from "node:fs/promises";
import { test, expect } from "./fixtures";
import { waitForGenerate } from "./test-helpers";

test.describe("Microtonal tuning export", () => {
  test.beforeEach(async ({ page, compoundInput, generateButton }) => {
    await compoundInput.fill("caffeine");
    await expect(compoundInput).toHaveValue("caffeine");
    await waitForGenerate(page, () => generateButton.click());
    await page.getByRole("button", { name: "Microtonal Keyboard" }).click();

    await page.getByRole("slider", { name: "W key cents" }).fill("100");
    await page.getByRole("slider", { name: "E key cents" }).fill("-200");
    await expect(
      page.getByRole("slider", { name: "W key cents" })
    ).toHaveAttribute("aria-valuetext", "+100 cents");
    await expect(
      page.getByRole("slider", { name: "E key cents" })
    ).toHaveAttribute("aria-valuetext", "-200 cents");
  });

  for (const ext of ["scl", "ascl"]) {
    test(`Export .${ext} downloads the tuning relative to the lowest key`, async ({
      page,
    }) => {
      const [download] = await Promise.all([
        page.waitForEvent("download"),
        page.getByRole("button", { name: `Export .${ext}` }).click(),
      ]);

      const filename = download.suggestedFilename();
      expect(filename).toMatch(new RegExp(`^Caffeine-MSBNK-[\\w-]+\\.${ext}$`));

      const content = await readFile(await download.path(), "utf8");
      const lines = content.split("\n");
      expect(lines[0]).toBe(`! ${filename}`);

      const countIndex = lines.findIndex((line) => /^\d+$/.test(line));
      expect(lines[countIndex]).toBe("12");
      const intervals = lines.slice(countIndex + 2);
      expect(intervals).toEqual([
        ...Array(11).fill("200.000000"),
        "300.000000",
      ]);

      if (ext === "ascl") {
        const reference = (261.63 * 2 ** (-200 / 1200)).toFixed(4);
        expect(lines).toContain(
          `! Reference: ${reference} Hz (C4 * lowest ratio)`
        );
      }
    });
  }
});
