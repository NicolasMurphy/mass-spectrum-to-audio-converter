import { test, expect } from "./fixtures";
import { waitForGenerate } from "./test-helpers";

test.describe("Piano keyboard shortcuts", () => {
  test("letter keys play the piano except while typing in a text field", async ({
    page,
    compoundInput,
  }) => {
    const activeKeys = page.locator(".ReactPiano__Key--active");

    await compoundInput.fill("caffeine");
    await waitForGenerate(page, () => page.keyboard.press("Enter"));
    await expect(page.locator(".ReactPiano__Key").first()).toBeVisible();
    await compoundInput.blur();

    await test.step("body focus activates a key", async () => {
      await page.keyboard.down("a");
      await expect(activeKeys).toHaveCount(1);
      await page.keyboard.up("a");
      await expect(activeKeys).toHaveCount(0);
    });

    await test.step("typing in the spectrum textarea does not", async () => {
      await page.getByRole("button", { name: "Custom" }).click();
      await page.getByRole("textbox", { name: "Spectrum Data" }).focus();
      await page.keyboard.down("a");
      await expect(page.getByRole("textbox", { name: "Spectrum Data" })).toHaveValue("a");
      await expect(activeKeys).toHaveCount(0);
      await page.keyboard.up("a");
    });

    await test.step("typing in the remounted compound input does not", async () => {
      await page.getByRole("button", { name: "MassBank" }).click();
      await compoundInput.focus();
      await page.keyboard.down("a");
      await expect(compoundInput).toHaveValue("caffeinea");
      await expect(activeKeys).toHaveCount(0);
      await page.keyboard.up("a");
    });
  });

  test("Poly and Mono report which one is pressed", async ({
    page,
    compoundInput,
  }) => {
    await compoundInput.fill("caffeine");
    await waitForGenerate(page, () => page.keyboard.press("Enter"));

    const voiceMode = page.getByRole("group", { name: "Voice mode" });
    const poly = voiceMode.getByRole("button", { name: "Poly", exact: true });
    const mono = voiceMode.getByRole("button", { name: "Mono", exact: true });
    await expect(poly).toHaveAttribute("aria-pressed", "true");
    await expect(mono).toHaveAttribute("aria-pressed", "false");

    await mono.click();
    await expect(mono).toHaveAttribute("aria-pressed", "true");
    await expect(poly).toHaveAttribute("aria-pressed", "false");
  });
});
