import { expect,test } from "@playwright/test";
import { detail } from "../../frontend/src/test/gd50Fixtures";
import { syntheticSectorComparison } from "../../frontend/src/test/sectorComparisonFixtures";

test("GD50 dashboard stays read-only and shows charts, actual gaps and responsive sector selection", async ({page}, testInfo)=>{
  let writes=0;
  await page.route("**/api/v1/**",async route=>{
    const url=new URL(route.request().url());
    if(route.request().method()!=="GET")writes++;
    if(url.pathname.endsWith("/scanner/gd50/collection"))return route.fulfill({json:{state:"IDLE"}});
    if(url.pathname.endsWith("/scanner/gd50/telegram-preview"))return route.fulfill({json:{enabled:false,preview:"US-Handelstag: 31.12.2026\nKein belegter Scannerlauf für diesen Handelstag.",last:null}});
    if(url.pathname.endsWith("/scanner/runs/run1"))return route.fulfill({json:{...detail,sector_comparison:syntheticSectorComparison}});
    if(url.pathname.endsWith("/scanner/runs"))return route.fulfill({json:[detail]});
    return route.fulfill({json:[]});
  });
  await page.goto("/scanner/gd50");
  await expect(page.getByRole("heading",{name:"Sektor- und Aktienscanner · GD50"})).toBeVisible();
  await expect(page.getByText("Auswahl teilweise / Datenlücken")).toBeVisible();
  await expect(page.getByRole("img",{name:/Tages-Schlusskurs und GD50 für DEMO/})).toBeVisible();
  await expect(page.getByRole("button",{name:"Sektoren und Aktien auswerten"})).toBeDisabled();
  const comparison=page.getByRole("region",{name:"Sektor-Kursvergleich"});
  await expect(comparison.getByRole("img",{name:"Sektorverläufe in Prozent über 20 US-Handelstage",exact:true})).toBeVisible();
  await expect(comparison.getByText("Kommunikationsdienste +6,4 %")).toBeVisible();
  await comparison.getByRole("button",{name:"120 Handelstage",exact:true}).click();
  await expect(comparison.getByRole("img",{name:"Sektorverläufe in Prozent über 120 US-Handelstage",exact:true})).toBeVisible();
  await comparison.getByRole("button",{name:"20 Handelstage",exact:true}).click();
  await comparison.getByRole("button",{name:/Gesundheit XLV/}).click();
  await expect(comparison.getByRole("button",{name:/Gesundheit XLV/})).toHaveAttribute("aria-pressed","false");
  await comparison.getByRole("button",{name:"Alle Kurven"}).click();
  await page.getByRole("region",{name:"Sektorentwicklung"}).getByRole("button",{name:/Informationstechnologie/}).click();
  await expect(page.getByText(/Keine belegten Signale im auswertbaren Teil/)).toBeVisible();
  await page.getByRole("button",{name:"Alle Kandidaten anzeigen"}).click();
  await page.getByRole("button",{name:"20 T",exact:true}).click();
  await expect(page.getByRole("button",{name:"20 T",exact:true})).toHaveAttribute("aria-pressed","true");
  await page.screenshot({path:testInfo.outputPath("gd50-desktop.png"),fullPage:true});
  await page.setViewportSize({width:390,height:844});
  await expect(page.getByRole("img",{name:/Tages-Schlusskurs und GD50 für DEMO/})).toBeVisible();
  await expect(comparison.getByRole("img",{name:"Sektorverläufe in Prozent über 20 US-Handelstage",exact:true})).toBeVisible();
  const widths=await page.evaluate(()=>({scroll:document.documentElement.scrollWidth,client:document.documentElement.clientWidth}));
  expect(widths.scroll).toBeLessThanOrEqual(widths.client+1);
  await page.screenshot({path:testInfo.outputPath("gd50-mobile.png"),fullPage:true});
  await page.getByRole("button",{name:"Telegram-Vorschau und Versandstatus"}).click();
  await expect(page.getByText("Aktienbericht nicht aktiviert",{exact:false})).toBeVisible();
  await expect(page.getByText("Kein belegter Scannerlauf",{exact:false})).toBeVisible();
  expect(writes).toBe(0);
});

test("sector-first workflow does not need holdings and only starts upon explicit confirmation", async ({page})=>{
  let writes=0;
  let completed=false;
  await page.route("**/api/v1/**",async route=>{
    const url=new URL(route.request().url());
    if(route.request().method()==="POST"){
      expect(url.pathname.endsWith("/scanner/gd50/collection")).toBeTruthy();
      expect(route.request().postData()).toContain('name="sector_only"');
      expect(route.request().postData()).toContain('name="confirmed"');
      expect(route.request().postData()).not.toContain('name="originals"');
      writes++;
      completed=true;
      return route.fulfill({json:{state:"COMPLETE",phase:"Auswertung gespeichert",run_id:detail.id}});
    }
    if(url.pathname.endsWith("/scanner/gd50/collection"))return route.fulfill({json:completed?{state:"COMPLETE",run_id:detail.id}:{state:"IDLE"}});
    if(url.pathname.endsWith("/scanner/runs/run1"))return route.fulfill({json:detail});
    if(url.pathname.endsWith("/scanner/runs"))return route.fulfill({json:completed?[detail]:[]});
    return route.fulfill({json:[]});
  });
  await page.goto("/scanner/gd50");
  const button=page.getByRole("button",{name:"1. Sektoren ohne Bestandsdateien vergleichen"});
  await expect(button).toBeDisabled();
  await page.getByRole("checkbox",{name:/Privater Gebrauch/}).check();
  await expect(button).toBeEnabled();
  await button.click();
  await expect(page.getByRole("heading",{name:/Markt und Chancen/})).toBeVisible();
  expect(writes).toBe(1);
  await page.getByText("Originalbestände der positiven Sektoren herunterladen").click();
  await expect(page.getByRole("link",{name:"XLV XLSX"})).toBeVisible();
  await expect(page.getByRole("link",{name:"XLK XLSX"})).toHaveCount(0);
});
