import { ProductMatrixDialog } from "@product_matrix/js/product_matrix_dialog";
import { patch } from "@web/core/utils/patch";
import { useHotkey } from "@web/core/hotkeys/hotkey_hook";
import { onMounted, useRef, useState } from "@odoo/owl";

const LARGE_VARIANT_COUNT = 24;
const LARGE_COLUMN_COUNT = 10;
const LARGE_ROW_COUNT = 8;

const normalizeSearch = (value) =>
    (value || "")
        .toString()
        .replace(/[\u2022]+/g, " ")
        .replace(/\s+/g, " ")
        .trim()
        .toLowerCase();

const formatLabel = (value) =>
    (value || "")
        .toString()
        .replace(/[\u2022]+/g, " ")
        .replace(/\s+/g, " ")
        .trim();

const matchesSearch = (value, query) => normalizeSearch(value).includes(query);

patch(ProductMatrixDialog.prototype, {
    setup() {
        this.size = "xl";

        const productMatrixRef = useRef("productMatrix");
        useHotkey("enter", () => this._onConfirm(), {
            bypassEditableProtection: true,
            area: () => productMatrixRef.el,
        });

        this.variantUi = useState({
            query: "",
            viewMode: this.shouldUseCompactListByDefault ? "list" : "matrix",
            quantities: this._buildInitialQuantities(),
        });
        this.onVariantSearchInput = this.onVariantSearchInput.bind(this);
        this.clearVariantSearch = this.clearVariantSearch.bind(this);
        this.switchToListView = this.switchToListView.bind(this);
        this.switchToMatrixView = this.switchToMatrixView.bind(this);
        this.onMatrixCellInput = this.onMatrixCellInput.bind(this);
        if (this.hasLargeVariantSet) {
            this.size = "fullscreen";
        }

        onMounted(() => {
            const inputs = productMatrixRef.el?.getElementsByClassName("o_matrix_input") || [];
            const inputList = Array.from(inputs);
            if (!inputList.length) {
                return;
            }

            const editedCellAttributes = this.props.editedCellAttributes || "";
            const relevantInput = editedCellAttributes.length
                ? inputList.find(
                    (matrixInput) =>
                        matrixInput.attributes.ptav_ids?.nodeValue === editedCellAttributes
                )
                : null;
            (relevantInput || inputList[0])?.select();
        });
    },

    get variantSearchQuery() {
        return this.variantUi.query;
    },

    get activeViewMode() {
        return this.variantUi.viewMode;
    },

    get showListView() {
        return this.activeViewMode === "list";
    },

    get showViewToggle() {
        return this.totalVariantCount > 8;
    },

    get totalVariantCount() {
        return this._getAllVariantItems().length;
    },

    get visibleVariantCount() {
        return this.visibleVariantItems.length;
    },

    get matrixColumnCount() {
        return Math.max((this.props.header || []).length - 1, 0);
    },

    get matrixRowCount() {
        return (this.props.rows || []).length;
    },

    get hasLargeVariantSet() {
        return (
            this.totalVariantCount > LARGE_VARIANT_COUNT
            || this.matrixColumnCount > LARGE_COLUMN_COUNT
            || this.matrixRowCount > LARGE_ROW_COUNT
        );
    },

    get shouldUseCompactListByDefault() {
        return this.hasLargeVariantSet;
    },

    get filteredMatrixHeader() {
        return this._getFilteredMatrixData().header;
    },

    get filteredMatrixRows() {
        return this._getFilteredMatrixData().rows;
    },

    get hasVisibleMatrixResults() {
        return this.filteredMatrixRows.length > 0;
    },

    get visibleVariantItems() {
        const header = Array.isArray(this.props.header) ? this.props.header : [];
        const rows = Array.isArray(this.props.rows) ? this.props.rows : [];
        const defaultLabel = formatLabel(this.props.header?.[0]?.name) || "Variant";
        const query = normalizeSearch(this.variantUi.query);

        return rows.flatMap((row) => {
            const rowLabel = formatLabel(row?.[0]?.name);
            return row.slice(1).flatMap((cell, columnOffset) => {
                if (!cell?.is_possible_combination) {
                    return [];
                }
                const columnLabel = formatLabel(header[columnOffset + 1]?.name);
                const internalReference = formatLabel(cell?.default_code);
                if (
                    query
                    && !matchesSearch(rowLabel, query)
                    && !matchesSearch(columnLabel, query)
                    && !matchesSearch(internalReference, query)
                ) {
                    return [];
                }
                const primaryLabel = columnLabel || rowLabel || defaultLabel;
                const secondaryLabel =
                    rowLabel && columnLabel ? rowLabel : false;
                return [{
                    key: this._getCellKey(cell),
                    cell,
                    ptavIdsString: this._getCellKey(cell),
                    primaryLabel,
                    secondaryLabel,
                    internalReference,
                }];
            });
        });
    },

    onVariantSearchInput(event) {
        this.variantUi.query = event.target.value;
    },

    clearVariantSearch() {
        this.variantUi.query = "";
    },

    switchToListView() {
        this.variantUi.viewMode = "list";
    },

    switchToMatrixView() {
        this.variantUi.viewMode = "matrix";
    },

    getCellQtyValue(cell) {
        const cellKey = this._getCellKey(cell);
        return this.variantUi.quantities[cellKey] ?? String(cell?.qty ?? 0);
    },

    onMatrixCellInput(cell, event) {
        this.variantUi.quantities[this._getCellKey(cell)] = event.target.value;
    },

    _getFilteredMatrixData() {
        const header = Array.isArray(this.props.header) ? this.props.header : [];
        const rows = Array.isArray(this.props.rows) ? this.props.rows : [];
        const query = normalizeSearch(this.variantUi.query);

        if (!query) {
            return { header, rows };
        }

        const matchingCellPositions = [];
        const matchingColumnIndexes = header.reduce((indexes, cell, index) => {
            if (index && matchesSearch(cell?.name, query)) {
                indexes.push(index);
            }
            return indexes;
        }, []);

        const matchingRowIndexes = rows.reduce((indexes, row, index) => {
            if (matchesSearch(row?.[0]?.name, query)) {
                indexes.push(index);
            }
            row.slice(1).forEach((cell, columnOffset) => {
                if (matchesSearch(cell?.default_code, query)) {
                    matchingCellPositions.push({
                        rowIndex: index,
                        columnIndex: columnOffset + 1,
                    });
                }
            });
            return indexes;
        }, []);

        if (
            !matchingColumnIndexes.length
            && !matchingRowIndexes.length
            && !matchingCellPositions.length
        ) {
            return {
                header,
                rows: [],
            };
        }

        const cellColumnIndexes = matchingCellPositions.map((position) => position.columnIndex);
        const cellRowIndexes = matchingCellPositions.map((position) => position.rowIndex);
        const visibleColumnIndexes = matchingColumnIndexes.length || cellColumnIndexes.length
            ? [0, ...new Set([...matchingColumnIndexes, ...cellColumnIndexes])]
            : header.map((cell, index) => index);
        const visibleRows = matchingRowIndexes.length || cellRowIndexes.length
            ? [...new Set([...matchingRowIndexes, ...cellRowIndexes])].map((index) => rows[index])
            : rows;

        return {
            header: visibleColumnIndexes
                .map((index) => header[index])
                .filter((cell) => cell !== undefined),
            rows: visibleRows.map((row) =>
                visibleColumnIndexes
                    .map((index) => row[index])
                    .filter((cell) => cell !== undefined)
            ),
        };
    },

    _getCellKey(cell) {
        return (cell?.ptav_ids || []).join(",");
    },

    _buildInitialQuantities() {
        const quantities = {};
        for (const variant of this._getAllVariantItems()) {
            quantities[variant.key] = String(variant.cell.qty ?? 0);
        }
        return quantities;
    },

    _getAllVariantItems() {
        const header = Array.isArray(this.props.header) ? this.props.header : [];
        const rows = Array.isArray(this.props.rows) ? this.props.rows : [];
        const defaultLabel = formatLabel(header[0]?.name) || "Variant";

        return rows.flatMap((row) => {
            const rowLabel = formatLabel(row?.[0]?.name);
            return row.slice(1).flatMap((cell, columnOffset) => {
                if (!cell?.is_possible_combination) {
                    return [];
                }
                const columnLabel = formatLabel(header[columnOffset + 1]?.name);
                return [{
                    key: this._getCellKey(cell),
                    cell,
                    primaryLabel: columnLabel || rowLabel || defaultLabel,
                    secondaryLabel: rowLabel && columnLabel ? rowLabel : false,
                    internalReference: formatLabel(cell?.default_code),
                }];
            });
        });
    },

    _onConfirm() {
        const matrixChanges = [];

        for (const variant of this._getAllVariantItems()) {
            const currentValue = this.variantUi.quantities[variant.key];
            if (currentValue === undefined || currentValue === null) {
                continue;
            }

            const normalizedValue = currentValue.toString().trim();
            if (normalizedValue === "") {
                continue;
            }

            const parsedQty = Number(normalizedValue);
            if (Number.isNaN(parsedQty) || parsedQty === Number(variant.cell.qty || 0)) {
                continue;
            }

            matrixChanges.push({
                qty: parsedQty,
                ptav_ids: variant.cell.ptav_ids,
            });
        }

        if (matrixChanges.length > 0) {
            this.props.record.update({
                grid: JSON.stringify({
                    changes: matrixChanges,
                    product_template_id: this.props.product_template_id,
                }),
                grid_update: true,
            });
        }
        this.props.close();
    },
});
