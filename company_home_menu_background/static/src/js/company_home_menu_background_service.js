/** @odoo-module **/

import { HomeMenu } from "@web_enterprise/webclient/home_menu/home_menu";
import { user, userBus } from "@web/core/user";
import { useBus, useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { onMounted, onPatched, onWillStart, onWillUnmount, useState } from "@odoo/owl";

const BACKGROUND_CLASS = "o_home_menu_background_custom";

patch(HomeMenu.prototype, {
    setup() {
        super.setup();
        this.orm = useService("orm");
        this.companyHomeMenuBackground = useState({
            url: "",
            custom: false,
        });

        const syncBodyClass = () => {
            document.body?.classList.toggle(
                BACKGROUND_CLASS,
                Boolean(
                    this.companyHomeMenuBackground.custom && this.companyHomeMenuBackground.url
                )
            );
        };

        this.loadCompanyHomeMenuBackground = async () => {
            const companyId = user.activeCompany?.id;
            if (!companyId) {
                this.companyHomeMenuBackground.url = "";
                this.companyHomeMenuBackground.custom = false;
                return;
            }

            try {
                const config = await this.orm.call(
                    "res.company",
                    "get_home_menu_background_data",
                    [[companyId]]
                );
                this.companyHomeMenuBackground.url = config?.url || "";
                this.companyHomeMenuBackground.custom = Boolean(config?.custom && config?.url);
            } catch {
                this.companyHomeMenuBackground.url = "";
                this.companyHomeMenuBackground.custom = false;
            }
        };

        onWillStart(this.loadCompanyHomeMenuBackground);
        onMounted(syncBodyClass);
        onPatched(syncBodyClass);
        onWillUnmount(() => {
            document.body?.classList.remove(BACKGROUND_CLASS);
        });

        useBus(userBus, "ACTIVE_COMPANIES_CHANGED", this.loadCompanyHomeMenuBackground);
    },

    get backgroundImageUrl() {
        return this.companyHomeMenuBackground.url;
    },
});
