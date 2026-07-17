/**
 * Jordan eFatoora — Sales Invoice client-side extensions.
 *
 * Adds action buttons and field behaviour to the Sales Invoice form.
 */

frappe.ui.form.on("Sales Invoice", {
  refresh(frm) {
    if (frm.doc.docstatus === 1) {
      // Submit eInvoice manually (if auto-submit is off or it failed)
      if (
        !frm.doc.jordan_einvoice_uuid ||
        frm.doc.jordan_einvoice_status === "Failed" ||
        frm.doc.jordan_einvoice_status === "Rejected"
      ) {
        frm.add_custom_button(
          __("Submit eInvoice"),
          () => jordan_einvoice.submit_einvoice(frm),
          __("Jordan eFatoora")
        );
      }

      // Download XML
      if (frm.doc.jordan_einvoice_uuid) {
        frm.add_custom_button(
          __("Download XML"),
          () => jordan_einvoice.download_xml(frm),
          __("Jordan eFatoora")
        );
      }

      // Show status badge
      jordan_einvoice.show_status_badge(frm);
    }
  },

  jordan_invoice_type(frm) {
    // Warn if switching type after UUID was already generated
    if (frm.doc.jordan_einvoice_uuid && frm.doc.docstatus === 0) {
      frappe.msgprint(
        __(
          "Changing the invoice type will require re-submitting the eInvoice to ISTD."
        ),
        __("Jordan eFatoora")
      );
    }
  },
});

window.jordan_einvoice = {
  submit_einvoice(frm) {
    frappe.confirm(
      __("Submit this invoice to Jordan ISTD eFatoora system?"),
      () => {
        frappe.call({
          method:
            "jordan_einvoice.api.einvoice.submit_einvoice_from_ui",
          args: {
            doctype: frm.doc.doctype,
            docname: frm.doc.name,
          },
          freeze: true,
          freeze_message: __("Submitting eInvoice to ISTD..."),
          callback(r) {
            if (!r.exc) {
              frappe.show_alert(
                { message: __("eInvoice submitted successfully!"), indicator: "green" },
                5
              );
              frm.reload_doc();
            }
          },
        });
      }
    );
  },

  download_xml(frm) {
    const log_name = frappe.db.get_value(
      "Jordan eInvoice Log",
      { reference_name: frm.doc.name },
      "name",
      (r) => {
        if (r && r.name) {
          frappe.call({
            method:
              "jordan_einvoice.jordan_einvoice_module.doctype.jordan_einvoice_log.jordan_einvoice_log.JordanEInvoiceLog.download_xml",
            args: { name: r.name },
            callback(resp) {
              if (resp.message) {
                const blob = new Blob([resp.message], {
                  type: "application/xml",
                });
                const url = URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = `${frm.doc.name}_einvoice.xml`;
                a.click();
                URL.revokeObjectURL(url);
              }
            },
          });
        }
      }
    );
  },

  show_status_badge(frm) {
    const status = frm.doc.jordan_einvoice_status;
    if (!status) return;
    const colors = {
      Submitted: "green",
      Pending: "orange",
      Rejected: "red",
      Failed: "red",
      Cancelled: "grey",
    };
    const color = colors[status] || "grey";
    frm.dashboard.add_badge(
      `<span class="badge badge-${color}">${__("Jordan eInvoice")}: ${__(status)}</span>`
    );
  },
};
