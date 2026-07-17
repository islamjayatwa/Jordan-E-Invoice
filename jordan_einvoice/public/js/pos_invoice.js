/**
 * Jordan eFatoora — POS Invoice client-side extensions.
 */

frappe.ui.form.on("POS Invoice", {
  refresh(frm) {
    if (frm.doc.docstatus === 1) {
      if (
        !frm.doc.jordan_einvoice_uuid ||
        frm.doc.jordan_einvoice_status === "Failed"
      ) {
        frm.add_custom_button(
          __("Submit eInvoice"),
          () => jordan_einvoice.submit_einvoice(frm),
          __("Jordan eFatoora")
        );
      }
      jordan_einvoice.show_status_badge(frm);
    }
  },
});
