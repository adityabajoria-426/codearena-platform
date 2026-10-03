import { chromium } from 'playwright';
import { mkdirSync } from 'node:fs';
const dir='../../docs/screenshots';
mkdirSync(dir,{recursive:true});
const browser=await chromium.launch({headless:true,executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH||undefined,args:['--no-sandbox','--disable-dev-shm-usage']});
async function login(page,email) {
  await page.goto('http://localhost:3000/login');
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password',{exact:true}).fill('ArenaDemo!2026');
  await page.getByRole('button',{name:'Sign in',exact:true}).click();
  await page.waitForURL('http://localhost:3000/');
  await page.getByRole('heading',{name:/Welcome back/,level:1}).waitFor();
}
try {
  const page=await browser.newPage({viewport:{width:1440,height:1080},deviceScaleFactor:1});
  await login(page,'student@codearena.local');
  await page.screenshot({path:dir+'/dashboard.png',fullPage:true});
  await page.goto('http://localhost:3000/problems/delivered-shipments');
  await page.locator('.monaco-editor .view-lines').waitFor();
  await page.screenshot({path:dir+'/workspace.png',fullPage:true});
  await page.goto('http://localhost:3000/contests');
  await page.getByRole('link',{name:/Campus SQL Sprint/}).waitFor();
  await page.screenshot({path:dir+'/contests.png',fullPage:true});
  await page.goto('http://localhost:3000/learn');
  await page.getByRole('heading',{name:'SQL Essentials',exact:true}).waitFor();
  await page.screenshot({path:dir+'/learning.png',fullPage:true});
  await page.goto('http://localhost:3000/learn/sql-essentials');
  await page.locator('.learning-step').first().waitFor();
  await page.screenshot({path:dir+'/learning-path.png',fullPage:true});
  await page.goto('http://localhost:3000/account');
  await page.getByRole('button',{name:'Change password',exact:true}).waitFor();
  await page.screenshot({path:dir+'/account-security.png',fullPage:true});
  await page.goto('http://localhost:3000/notifications');
  await page.getByRole('link',{name:'Delivered Shipments: accepted.',exact:true}).first().waitFor();
  await page.screenshot({path:dir+'/notifications.png',fullPage:true});
  await page.setViewportSize({width:390,height:844});
  await page.goto('http://localhost:3000/learn');
  await page.getByRole('heading',{name:'SQL Essentials',exact:true}).waitFor();
  await page.screenshot({path:dir+'/mobile-learning.png',fullPage:true});
  await page.goto('http://localhost:3000/');
  await page.getByRole('heading',{name:/Welcome back/,level:1}).waitFor();
  await page.screenshot({path:dir+'/mobile.png',fullPage:true});
  await page.setViewportSize({width:1440,height:1080});
  await login(page,'recruiter@codearena.local');
  await page.goto('http://localhost:3000/assessments');
  await page.getByRole('heading',{name:'Your next opportunity.'}).waitFor();
  const screening=page.getByRole('link',{name:/SQL screening/}).first();
  await screening.waitFor();
  {
    await screening.click();
    await page.locator('.assessment-report tbody').waitFor();
    await page.screenshot({path:dir+'/recruiter-assessment.png',fullPage:true});
  }
  await login(page,'admin@codearena.local');
  await page.goto('http://localhost:3000/operations');
  await page.getByRole('heading',{name:'Audit trail'}).waitFor();
  await page.screenshot({path:dir+'/operations.png',fullPage:true});
  console.log('Captured v4.1 screenshots from the live application.');
} finally {await browser.close();}
