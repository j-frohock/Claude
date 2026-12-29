// Puts the renders from art.py on the brand background: node art.js <outdir>
const {chromium} = require('playwright'), fs = require('fs'), path = require('path');
const dir = path.resolve(process.argv[2]), img = n => `data:image/png;base64,${fs.readFileSync(path.join(dir, n)).toString('base64')}`;
const blue = '#0f5c99', pages = {
  // YouTube crops this to a circle, so everything stays inside it
  'avatar.png': [800, 800, `<body style="margin:0;height:800px;overflow:hidden;background:${blue}"><img src="${img('avatar_3d.png')}" width="880" style="margin:-40px">`],
  // Phones show only the middle 1544 x 423 of the banner
  'banner.png': [2560, 1440, `<body style="margin:0;height:1440px;background:${blue};color:#fff;position:relative;text-align:center;font-family:'Inter Display',Inter,sans-serif">
    <div style="position:absolute;inset:526px 0 auto;font-weight:800;font-size:136px;line-height:1;letter-spacing:-.035em">Cutaway Labs</div>
    <div style="position:absolute;inset:676px 0 auto;font-weight:600;font-size:44px;line-height:1">See the hidden part of everyday things</div>
    <img src="${img('pen_3d.png')}" style="position:absolute;left:-250px;top:680px" width="2560">`],
};
(async () => {
  const b = await chromium.launch();
  await Promise.all(Object.entries(pages).map(async ([f, [width, height, html]]) => {
    const p = await b.newPage({viewport: {width, height}});
    await p.setContent('<!DOCTYPE html><meta charset=utf-8>' + html);
    await p.screenshot({path: path.join(__dirname, f)});
  }));
  await b.close();
})();
