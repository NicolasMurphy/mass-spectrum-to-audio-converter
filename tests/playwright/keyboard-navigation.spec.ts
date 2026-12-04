import { test, expect } from "./fixtures";
import { waitForGenerate } from "./test-helpers";

test.describe("Keyboard Navigation", () => {
  test("pressing Enter on the compound name field submits the form", async ({
    page,
    compoundInput,
  }) => {
    await compoundInput.fill("caffeine");
    await expect(compoundInput).toHaveValue("caffeine");
    await compoundInput.focus();

    await waitForGenerate(page, () => page.keyboard.press("Enter"));

    await expect(page.getByText("Success!")).toBeVisible();
    await expect(page.locator("audio")).toBeVisible();
  });

  test("pressing Enter while focused on textarea does NOT submit the form", async ({
    page,
  }) => {
    const customTab = page.getByRole("button", { name: "Custom" });
    await customTab.click();

    const spectrumTextarea = page.getByRole("textbox", { name: "Spectrum Data" });
    await spectrumTextarea.fill("73.04 100\n150.05 50\n200.1 75");
    await spectrumTextarea.focus();

    await spectrumTextarea.press("Enter");

    await expect(page.getByText("Success!")).not.toBeVisible();

    await expect(spectrumTextarea).toBeFocused();
  });

  test("the Enter key shortcut works end-to-end", async ({
    page,
    compoundInput,
  }) => {
    await compoundInput.fill("caffeine");
    await expect(compoundInput).toHaveValue("caffeine");

    await waitForGenerate(page, () => page.keyboard.press("Enter"));

    await expect(page.getByText("Success!")).toBeVisible();
    await expect(
      page.getByRole("heading", { name: /Mass Spectrum Data/ })
    ).toBeVisible();
    await expect(
      page.getByRole("heading", { name: "Audio Transformation Data" })
    ).toBeVisible();
    await expect(page.locator("audio")).toBeVisible();

    await expect(page.getByText("Compound: Caffeine")).toBeVisible();
    await expect(page.getByText(/Accession:/)).toBeVisible();
  });

  test("pressing Enter on a sortable column header toggles its sort", async ({
    page,
    compoundInput,
  }) => {
    await compoundInput.fill("caffeine");
    await waitForGenerate(page, () => page.keyboard.press("Enter"));

    const mzHeader = page.getByRole("columnheader", { name: "m/z" });
    const firstMz = page
      .getByRole("table")
      .first()
      .locator("tbody tr")
      .first()
      .locator("td")
      .first();
    await expect(mzHeader).toHaveAttribute("aria-sort", "ascending");
    await expect(firstMz).toHaveText("101.0000");

    const mzButton = mzHeader.getByRole("button", { name: "m/z" });
    await mzButton.focus();
    await mzButton.press("Enter");

    await expect(mzHeader).toHaveAttribute("aria-sort", "descending");
    await expect(firstMz).toHaveText("636.0000");
    await expect(mzButton).toBeFocused();
  });

  test("pressing Enter on the Download WAV link does NOT start a new generation", async ({
    page,
    compoundInput,
  }) => {
    await compoundInput.fill("caffeine");
    await waitForGenerate(page, () => page.keyboard.press("Enter"));

    const generateRequests: string[] = [];
    page.on("request", (request) => {
      if (/\/(massbank|custom)\//.test(request.url())) {
        generateRequests.push(request.url());
      }
    });

    const downloadLink = page.getByRole("link", { name: "Download WAV" });
    const href = await downloadLink.getAttribute("href");
    await downloadLink.focus();
    await Promise.all([
      page.waitForEvent("download", { timeout: 5000 }),
      downloadLink.press("Enter"),
    ]);

    await expect(downloadLink).toHaveAttribute("href", href!);
    expect(generateRequests).toEqual([]);
  });

  test("pressing Enter on the audio player does NOT start a new generation", async ({
    page,
    compoundInput,
  }) => {
    await compoundInput.fill("caffeine");
    await waitForGenerate(page, () => page.keyboard.press("Enter"));

    const audio = page.locator("audio");
    const src = await audio.getAttribute("src");
    await audio.focus();
    await audio.press("Enter");

    await expect(audio).toHaveAttribute("src", src!);
    await expect(page.getByText("Success!")).toBeVisible();
  });

  test("pressing r while the help modal is open does NOT fill a random compound", async ({
    page,
    compoundInput,
  }) => {
    await page.getByRole("button", { name: "How to use this app" }).click();
    await expect(
      page.getByRole("heading", { name: "How to Use This App" })
    ).toBeVisible();

    await page.keyboard.press("r");

    await expect(compoundInput).toHaveValue("");
  });

  test("pressing r with body focus fills a random compound", async ({
    page,
    compoundInput,
  }) => {
    await page.keyboard.press("r");

    await expect(compoundInput).not.toHaveValue("");
  });

  test("typing r in the compound input does NOT trigger a random compound", async ({
    compoundInput,
  }) => {
    await compoundInput.press("r");

    await expect(compoundInput).toHaveValue("r");
  });

  test("pressing ArrowDown then Enter selects a suggestion and submits", async ({
    page,
    compoundInput,
  }) => {
    // type partial compound name to trigger suggestions
    await compoundInput.fill("caff");
    await expect(compoundInput).toHaveValue("caff");

    const suggestionList = page.getByRole("listbox", {
      name: "Compound suggestions",
    });
    await expect(suggestionList).toBeVisible();
    await expect(compoundInput).toHaveAttribute("aria-expanded", "true");
    await expect(compoundInput).not.toHaveAttribute("aria-activedescendant");

    await compoundInput.press("ArrowDown");
    const firstOption = suggestionList.getByRole("option").first();
    await expect(firstOption).toHaveClass(/bg-blue-100/);
    await expect(firstOption).toHaveAttribute("aria-selected", "true");
    await expect(compoundInput).toHaveAttribute(
      "aria-activedescendant",
      (await firstOption.getAttribute("id"))!
    );

    // Enter now selects the highlighted suggestion (calls e.preventDefault, closes list)
    await compoundInput.press("Enter");

    await expect(suggestionList).not.toBeVisible();
    await expect(compoundInput).toHaveAttribute("aria-expanded", "false");
    await expect(compoundInput).not.toHaveAttribute("aria-activedescendant");
    await expect(compoundInput).toHaveValue("Caffearin");

    // press Enter again (global handler) to submit the form
    await waitForGenerate(page, () => page.keyboard.press("Enter"));

    await expect(page.getByText("Success!")).toBeVisible();
  });

  test("hovering a suggestion does not move the keyboard selection", async ({
    page,
    compoundInput,
  }) => {
    await compoundInput.fill("caff");
    const options = page
      .getByRole("listbox", { name: "Compound suggestions" })
      .getByRole("option");
    await options.nth(2).hover();
    await expect(compoundInput).not.toHaveAttribute("aria-activedescendant");

    await compoundInput.press("ArrowDown");
    await expect(options.first()).toHaveAttribute("aria-selected", "true");
    await expect(options.nth(2)).toHaveAttribute("aria-selected", "false");
  });
});
