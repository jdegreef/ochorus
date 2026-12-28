import { defineParams } from '@sveltejs/kit/params';
import { CATALOG, type CatalogKind } from '#lib/adminCatalog.ts';

const isCatalogKind = (param: string): param is CatalogKind => Object.hasOwn(CATALOG, param);

export const params = defineParams({
	/** `/content/<kind>` for the inventory lists `#lib/adminCatalog` defines — one
	 *  route for every kind, so adding a kind is a `CATALOG` entry, not a folder. */
	catalogKind: (param) => (isCatalogKind(param) ? param : undefined)
});
