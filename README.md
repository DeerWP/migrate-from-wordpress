# Migrate from WordPress and WooCommerce to DeerWP

A guide and two small Python scripts for moving a WordPress or WooCommerce site to [DeerWP](https://www.deerwp.com/en), a self-hosted ecommerce platform. The import tool itself is part of DeerWP; the scripts here check your export file before the import and your old addresses after it.

This guide describes DeerWP as of v4.32.0. [Tiếng Việt](#tiếng-việt)

## What is imported

| Content | What to expect |
| --- | --- |
| Simple and variable products | With variations, images, categories, brands and specifications |
| Sale prices | Need exactly one sale price list in the store. Scheduled sales are not imported |
| Stock | Needs a stock location on the sales channel. On a repeat import, the store's own stock figure is kept |
| Posts and pages | Private ones arrive as drafts |
| Elementor pages | Converted to blocks. Widgets that cannot be converted become placeholders that visitors do not see |
| WPBakery pages | Text only; the layout has to be rebuilt |
| Menus | Created, then placed in the header or footer by you |
| Product reviews | Approved reviews with a star rating, for products in the same import |
| SEO tags | From Rank Math and Yoast. A tag that uses a variable DeerWP does not have is left out |
| Title templates and redirects | From the Rank Math settings file. Exact-match rules with code 301, 302 or 410 |
| Contact Form 7, WPForms and Elementor forms | Created switched off, for you to review |
| WooCommerce orders | Archived for reference, and customers get no email. Orders in another currency are not imported |

## What is not imported

- Grouped, external and other special product types.
- Coupons.
- Plugin features, and content shown by plugin shortcodes.
- A second language. One import takes one language of a multilingual site.

If your shop depends on a plugin that has no replacement in DeerWP, staying on WooCommerce may be the better choice.

## Steps

### 1. Export

In WordPress, open **Tools > Export**, choose **All content** and download the `.xml` file. Above 200 MB, export one content type at a time, products first.

Optional files: Rank Math settings (`.json`), WPForms export (`.json`), and WooCommerce orders from the REST API (`GET /orders`, `.json`). Without the orders file, old orders have no line items.

### 2. Check the file

You need Python 3.9 or later and nothing else. The file stays on your computer.

```bash
python3 scripts/check_export.py export.xml --urls old-urls.txt
```

```text
In the file
      42  product
      18  post

To review
  No price: shoppers will see 'Contact us' (2)
      Rice cooker 2L; Steam oven
  SKU used more than once (1)
      RC-18 (Rice cooker 1.8L, Rice cooker 1.8L white)
```

(Sample output.) Fix what you can in WordPress, then export again. The script finds common problems; the preview in DeerWP is the full check.

### 3. Preview and import

1. In DeerWP, install the WordPress import app from the app store in **Settings**, then find the **WordPress** card on the import and export screen.
2. Upload the `.xml` file and any optional files, then choose **Preview**. Nothing is written at this step.
3. Read the result for each item: New, Update, Skip or Reject.
4. Confirm. The import runs in the background.

Keep the old site online until you finish, because images are downloaded from it. If the import stops, import the same file again: it continues without creating duplicates.

Importing the same file later can overwrite products, posts and pages you have edited in DeerWP since. Check the **Update** rows in the preview first.

### 4. Check old addresses

Published products, posts and pages whose address changes get a 301 redirect automatically. Addresses like `/?p=123` cannot be redirected. Test the list from step 2 before you change the DNS:

```bash
python3 scripts/check_redirects.py old-urls.txt https://new-site.example.com
```

It reports addresses that fail, land on the home page or go through several redirects. Add the missing ones on the redirects screen of the admin.

### 5. Go live

- Download the import's problem list (CSV) and work through it.
- Place a test order and check that it reaches the admin.
- Submit the new `sitemap.xml` in Google Search Console, and watch 404 errors daily for the first week.

Rankings can move for a while after any site move. Google's guide: [Site moves with URL changes](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes).

## Tiếng Việt

Hướng dẫn và hai script Python để chuyển website WordPress/WooCommerce sang DeerWP. Công cụ nhập nằm sẵn trong DeerWP; script ở đây kiểm tệp xuất trước khi nhập và kiểm đường dẫn cũ sau khi nhập.

1. Trong WordPress, vào **Công cụ › Xuất**, chọn **Tất cả nội dung**, tải tệp `.xml`.
2. Chạy `python3 scripts/check_export.py export.xml --urls old-urls.txt` để xem mục nào cần sửa. Tệp không rời khỏi máy bạn.
3. Trong DeerWP, tải tệp lên, bấm **Xem trước**, đọc từng ghi chú rồi mới nhập.
4. Chạy `python3 scripts/check_redirects.py old-urls.txt https://trang-moi` để tìm đường dẫn cũ bị lỗi, trước khi trỏ tên miền.

Không chuyển được: sản phẩm nhóm hoặc liên kết ngoài, mã giảm giá, chức năng của plugin, ngôn ngữ thứ hai.

Đọc thêm: [Chuyển nội dung từ WordPress sang DeerWP](https://www.deerwp.com/docs/chuyen-tu-wordpress) · [Hạn chế mất thứ hạng Google](https://www.deerwp.com/blog/chuyen-tu-woocommerce-han-che-mat-thu-hang)

## Related

[docs](https://github.com/DeerWP/docs) · [store-api-examples](https://github.com/DeerWP/store-api-examples) · [mcp-examples](https://github.com/DeerWP/mcp-examples)

MIT licence. It covers the code in this repository, not DeerWP itself.
