/** `fn` over `items`, `n` at a time. */
export async function inPool<T>(
	items: T[],
	n: number,
	fn: (item: T) => Promise<void>
): Promise<void> {
	const queue = [...items];
	const worker = async () => {
		while (queue.length) await fn(queue.shift()!);
	};
	await Promise.all(Array.from({ length: Math.min(n, queue.length) }, worker));
}
