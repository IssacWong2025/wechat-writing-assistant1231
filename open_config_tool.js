// 打开Streamlit配置界面并等待用户操作
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({
    headless: false,
    slowMo: 50
  });

  const context = await browser.newContext({
    viewport: { width: 1400, height: 900 }
  });

  const page = await context.newPage();

  try {
    console.log('🌐 打开 Streamlit 配置界面...');
    await page.goto('http://localhost:8501', {
      waitUntil: 'networkidle',
      timeout: 30000
    });

    console.log('✅ 页面已加载！');
    console.log('📝 请在浏览器中：');
    console.log('   1. 找到"xAI API配置"部分');
    console.log('   2. 输入你的xAI API key（格式类似：xai-...）');
    console.log('   3. 点击"保存配置"按钮');
    console.log('   4. 等待看到"配置已保存"提示');
    console.log('\n💡 完成后，告诉我，我会重新测试Twitter数据获取');

    console.log('\n⏳ 浏览器将保持打开状态...');

    // 保持浏览器打开，直到用户关闭
    await page.waitForTimeout(300000); // 等待5分钟

  } catch (error) {
    console.error('❌ 错误:', error.message);
  } finally {
    await browser.close();
  }
})();
